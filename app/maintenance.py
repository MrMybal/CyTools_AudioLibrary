"""Staged updates and credential storage, outside the job runtime and outside the UI thread.

Three streams stay distinct:
  * application : releases of this Tool's own GitHub repository (configured by the user; none is invented)
  * engine      : pinned upstream sources in runtime/sources (git, exact revisions)
  * weights     : the model catalogue, handled by install_model only
Updates are staged under runtime/updates, verified, activated while nothing runs, and keep a
backup for rollback. data/ is never part of a replacement. A token travels on stdin only.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import APP, ENGINE_SOURCES, LOGS, ROOT, RUNTIME, SETTINGS, TOOL_ID, configure_tls, read_json, runtime_python, write_json

UPDATES = RUNTIME/'updates'
BACKUPS = RUNTIME/'backups'
SERVICE = 'CyTools_AudioLibrary'
MAX_ARCHIVE_BYTES = 256*1024**2
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9_.-]+')


def say(text): print(text, flush=True)


def update_settings(): return read_json(SETTINGS/'updates.json')


def save_update_settings(values):
    current = update_settings()
    if values.get('tool_repository'):
        values['tool_repository'] = repository(values['tool_repository'])
        # the published repository is the default, not an override: storing it would freeze it if it ever moved
        if values['tool_repository'] == read_json(APP/'release.json').get('repository'): values['tool_repository'] = ''
    current.update(values); write_json(SETTINGS/'updates.json', current)
    return current


def repository(value):
    value = str(value).strip().removeprefix('https://github.com/').removesuffix('.git').rstrip('/')
    if not REPOSITORY.fullmatch(value) or value.split('/')[-1] in ('.', '..'): raise ValueError('Use a GitHub repository written owner/name')
    return value


def github(path):
    request = urllib.request.Request('https://api.github.com/'+path, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'CyTools-AudioLibrary-Updater'})
    try:
        with urllib.request.urlopen(request, timeout=30) as response: return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError({404: 'Repository or release not found on GitHub.', 403: 'GitHub rate limit reached for anonymous requests; retry later.'}
                           .get(error.code, 'GitHub answered HTTP '+str(error.code))) from error
    except urllib.error.URLError as error: raise RuntimeError('Network unavailable: '+str(error.reason)) from error


def ensure_idle():
    """Never replace the application or an engine while a worker of this Tool is alive."""
    import psutil
    for process in psutil.process_iter(['cmdline']):
        try:
            if str(APP/'worker.py') in (process.info['cmdline'] or []): raise RuntimeError('A model worker is running. Close the application or unload the models first.')
        except (psutil.NoSuchProcess, psutil.AccessDenied): pass


def normalise(tag): return str(tag).lstrip('vV').strip()


# -- application ---------------------------------------------------------------------
def configured_repository():
    """The repository entered in the Updates tab (e.g. a fork), else the one this application declares it is
    published from in app/release.json. Nothing else is ever guessed."""
    value = update_settings().get('tool_repository') or read_json(APP/'release.json').get('repository', '')
    return repository(value) if value else ''


def check_tool():
    from cyinstaller_bridge import application_check
    return application_check()


def safe_extract(archive, destination):
    """Reject traversal, absolute paths, drive letters, symlinks and oversized archives."""
    destination = Path(destination).resolve()
    with zipfile.ZipFile(archive) as bundle:
        if sum(info.file_size for info in bundle.infolist()) > MAX_ARCHIVE_BYTES: raise ValueError('Archive too large for an application update.')
        for info in bundle.infolist():
            name = info.filename
            if name.startswith('/') or '\\' in name or ':' in name or '..' in Path(name).parts: raise ValueError('Unsafe path in archive: '+name)
            if (info.external_attr >> 16) & 0o170000 == 0o120000: raise ValueError('Symbolic links are not allowed in a release.')
            if not (destination/name).resolve().is_relative_to(destination): raise ValueError('Archive entry escapes the staging folder: '+name)
        bundle.extractall(destination)


def verify_candidate(candidate):
    """Identity, ABI and minimum content of a staged application, before it may become pending."""
    from cytools_core import load_manifest
    manifest = load_manifest(candidate/'CyTool.json')
    if manifest['id'] != TOOL_ID: raise ValueError('This release belongs to another Tool: '+manifest['id'])
    release, local = read_json(candidate/'release.json'), read_json(APP/'release.json')
    if release.get('runtime_abi') != local.get('runtime_abi'):
        raise ValueError(f"This release needs another runtime ({release.get('runtime_abi')}); a full installation is required.")
    for required in ('gui/main.py', 'tool.py', 'worker.py', 'maintenance.py'):
        if not (candidate/required).is_file(): raise ValueError('Release is incomplete: '+required+' is missing.')
    if (candidate.parent/'data').exists() or (candidate/'data').exists(): raise ValueError('A release must not contain a data folder.')
    return release.get('version') or manifest['version']


def stage_archive(archive, digest):
    stage = UPDATES/'tool'/digest.lower()
    if (stage/'unpacked').exists(): shutil.rmtree(stage/'unpacked')
    safe_extract(archive, stage/'unpacked')
    candidate = stage/'unpacked'/'app'
    version = verify_candidate(candidate)
    write_json(SETTINGS/'tool-pending.json', {'app': str(candidate.relative_to(ROOT)).replace('\\', '/'), 'version': version})
    say('Release verified. It will be activated at the next start; data/ is preserved.')
    return version


def fetch_tool():
    from cyinstaller_bridge import command
    return command("update", "--download-only")


def apply_pending():
    return None


def refresh_bootstrap():
    """runtime/bootstrap.py is a copy of app/bootstrap.py: a release that changes the start-up brings its own."""
    source, target = APP/'bootstrap.py', ROOT/'runtime'/'bootstrap.py'
    if source.is_file() and (not target.is_file() or target.read_bytes() != source.read_bytes()):
        target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, target)


def rollback_tool():
    from cyinstaller_bridge import command
    return command("rollback")


# -- engine sources ---------------------------------------------------------------------
def git(*arguments, cwd=None):
    executable = shutil.which('git')
    if not executable: raise RuntimeError('git is required for engine updates.')
    result = subprocess.run([executable, *arguments], cwd=cwd, capture_output=True, text=True, creationflags=NO_WINDOW, timeout=600)
    if result.returncode: raise RuntimeError('git '+' '.join(arguments[:2])+' failed: '+result.stderr.strip()[-400:])
    return result.stdout.strip()


def active_revision(name):
    folder = ENGINE_SOURCES/name
    try: return git('-C', str(folder), 'rev-parse', 'HEAD') if (folder/'.git').is_dir() else ''
    except RuntimeError: return ''


def check_engine():
    spec = read_json(APP/'engine.json')['sources']; state = read_json(SETTINGS/'engine-update.json')
    for name, source in spec.items():
        head = git('ls-remote', source['repository'], 'HEAD').split()[0]
        if not re.fullmatch('[0-9a-f]{40}', head): raise RuntimeError('Unexpected answer from '+source['repository'])
        state[name] = {**state.get(name, {}), 'available': head}
        say(f"{name}: active {active_revision(name)[:12] or '-'}, newest upstream {head[:12]}")
    write_json(SETTINGS/'engine-update.json', state)
    return state


def fetch_engine():
    """Clone the newest upstream revision next to the active one; nothing active is touched."""
    spec = read_json(APP/'engine.json')['sources']; state = check_engine()
    for name, source in spec.items():
        revision = state[name]['available']
        if revision == active_revision(name): say(name+': already at the newest revision'); continue
        stage = UPDATES/'engine'/name/revision
        if not (stage/source['requiredFile']).is_file():
            if stage.exists(): shutil.rmtree(stage)
            stage.parent.mkdir(parents=True, exist_ok=True)
            git('clone', '--no-checkout', '--filter=blob:none', source['repository'], str(stage))
            git('-C', str(stage), 'checkout', '--detach', revision)
        if not (stage/source['requiredFile']).is_file(): raise RuntimeError(name+': the file used by the adapter no longer exists upstream; update refused.')
        subprocess.run([runtime_python(), '-m', 'py_compile', str(stage/source['requiredFile'])], check=True, creationflags=NO_WINDOW)
        state[name]['staged'] = revision; say(f'{name}: revision {revision[:12]} staged')
    write_json(SETTINGS/'engine-update.json', state)


def apply_engine():
    ensure_idle()
    state = read_json(SETTINGS/'engine-update.json'); previous = read_json(SETTINGS/'engine-previous.json')
    for name, entry in state.items():
        revision = entry.get('staged')
        if not revision: continue
        stage, target = UPDATES/'engine'/name/revision, ENGINE_SOURCES/name
        backup = BACKUPS/'sources'/f'{name}-{active_revision(name)[:12]}-{time.strftime("%Y%m%d-%H%M%S")}'
        backup.parent.mkdir(parents=True, exist_ok=True)
        if target.exists(): target.rename(backup); previous[name] = str(backup.relative_to(ROOT)).replace('\\', '/')
        stage.rename(target); entry.pop('staged'); say(f'{name}: revision {revision[:12]} activated (previous kept for rollback)')
    write_json(SETTINGS/'engine-update.json', state); write_json(SETTINGS/'engine-previous.json', previous)
    say('Validate the models with a real search; roll back if an adapter no longer loads.')


def rollback_engine():
    ensure_idle()
    previous = read_json(SETTINGS/'engine-previous.json')
    if not previous: raise RuntimeError('No previous engine source is recorded.')
    for name, relative in list(previous.items()):
        backup, target = ROOT/relative, ENGINE_SOURCES/name
        if not backup.is_dir(): continue
        parked = BACKUPS/'sources'/f'{name}-replaced-{time.strftime("%Y%m%d-%H%M%S")}'
        if target.exists(): target.rename(parked)
        backup.rename(target); previous.pop(name); say(name+': previous revision restored')
    write_json(SETTINGS/'engine-previous.json', previous)


def update_state():
    spec = read_json(APP/'engine.json').get('sources', {}); recorded = read_json(SETTINGS/'engine-update.json')
    return {'application': {'installed': read_json(APP/'release.json').get('version', '?'), 'pending': read_json(SETTINGS/'tool-pending.json').get('version'),
                            'available': read_json(SETTINGS/'tool-update.json').get('available')},
            'engine': {name: {'pinned': source['revision'], 'active': _cached_revision(name), **{k: v for k, v in recorded.get(name, {}).items() if k in ('available', 'staged')}}
                       for name, source in spec.items()}}


_revisions = {}
def _cached_revision(name):
    stamp = (ENGINE_SOURCES/name/'.git'/'HEAD')
    key = (name, stamp.stat().st_mtime if stamp.is_file() else 0)
    if key not in _revisions: _revisions.clear(); _revisions[key] = active_revision(name)
    return _revisions[key]


# -- credentials ------------------------------------------------------------------------------
def store_credential():
    token = json.load(sys.stdin).get('secret', '')
    if not token: raise RuntimeError('No token received.')
    import keyring
    keyring.set_password(SERVICE, 'huggingface', token)
    say('Token stored in the operating-system credential store. It is not written in jobs, settings or this log.')


def forget_credential():
    import keyring
    try: keyring.delete_password(SERVICE, 'huggingface')
    except Exception: pass
    say('Token removed from the credential store.')


class Task:
    """Non-blocking maintenance process for the interface; a secret travels on stdin only."""
    def __init__(self):
        self.process, self.status, self.action, self.handle = None, '', '', None
        self.log = LOGS/'maintenance.log'

    @property
    def busy(self): return self.process is not None and self.process.poll() is None

    def start(self, action, secret=''):
        if self.busy: return False
        self.log.parent.mkdir(parents=True, exist_ok=True)
        if self.handle: self.handle.close()
        self.handle = self.log.open('w', encoding='utf-8')
        self.process = subprocess.Popen([runtime_python(), str(APP/'maintenance.py'), action], stdin=subprocess.PIPE, stdout=self.handle, stderr=self.handle,
                                        text=True, encoding='utf-8', cwd=str(ROOT), creationflags=NO_WINDOW)
        if secret: self.process.stdin.write(json.dumps({'secret': secret}))
        self.process.stdin.close()
        self.action, self.status = action, 'Running: '+action
        return True

    def poll(self):
        if self.process and self.process.poll() is not None:
            self.status = ('Finished: ' if self.process.returncode == 0 else 'Failed: ')+self.action
            self.process = None
            if self.handle: self.handle.close(); self.handle = None
        try: return self.log.read_text(encoding='utf-8', errors='replace')[-6000:]
        except OSError: return ''

    def cancel(self):
        if not self.busy: return
        import psutil
        try: family = psutil.Process(self.process.pid).children(recursive=True)+[psutil.Process(self.process.pid)]
        except psutil.NoSuchProcess: family = []
        for member in family:
            try: member.terminate()
            except psutil.NoSuchProcess: pass
        _, alive = psutil.wait_procs(family, timeout=10)
        for member in alive:
            try: member.kill()
            except psutil.NoSuchProcess: pass
        self.process.wait(timeout=10); self.process = None
        if self.handle: self.handle.close(); self.handle = None
        self.status = 'Cancelled: '+self.action+' (staged files are kept)'


ACTIONS = {'login': store_credential, 'logout': forget_credential, 'tool-check': check_tool, 'tool-fetch': fetch_tool, 'tool-rollback': rollback_tool,
           'engine-check': check_engine, 'engine-fetch': fetch_engine, 'engine-apply': apply_engine, 'engine-rollback': rollback_engine}


def main():
    configure_tls()
    action = sys.argv[1] if len(sys.argv) > 1 else ''
    if action in ('auto-check', 'auto-download'):
        check_engine()
        if update_settings().get('tool_repository'): (fetch_tool if action == 'auto-download' else check_tool)()
        return
    if action not in ACTIONS: raise SystemExit('Usage: maintenance.py '+'|'.join(ACTIONS))
    ACTIONS[action]()


if __name__ == '__main__':
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    try: main()
    except Exception as exception:
        # A provider error may echo a credential: never print it for the login action.
        message = 'Storing the token failed: check the credential store of this system.' if len(sys.argv) > 1 and sys.argv[1] == 'login' else str(exception)
        say(type(exception).__name__+': '+message); raise SystemExit(1)
