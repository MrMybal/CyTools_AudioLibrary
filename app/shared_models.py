"""CyModelHub integration for this Tool’s model catalogue."""
from cytools_core.model_assets import ModelAssets, discovered, package

assets = ModelAssets()


def detect_local_models():
    from audiolib.registry import load_registry
    return [record for descriptor in load_registry().values() if descriptor._installed_private
            if (record := discovered(descriptor.install_dir, descriptor.hub_package(descriptor.receipt())))]
