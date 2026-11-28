#!/bin/sh
CYTOOLS_HOME=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ "$CYTOOLS_HOME" = "/opt/cy.tool.audiolibrary" ]; then
    exec "$CYTOOLS_HOME/runtime/python/bin/python" "$CYTOOLS_HOME/app/cyinstaller_debian.py" "$@"
fi
# Linux launcher (not executed by the author). Run app/install_linux.sh once first.
cd "$(dirname "$0")" || exit 1
if [ ! -x runtime/python/bin/python ]; then echo "Private runtime missing: run app/install_linux.sh"; exit 2; fi
exec runtime/python/bin/python runtime/bootstrap.py "$@"
