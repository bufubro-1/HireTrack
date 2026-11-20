from unittest.mock import patch

from app.config import get_settings
from tests.bdd_support import BddSettings

# Behave loads this module before step definitions import the module-level ASGI app.
with patch("app.config.get_settings", return_value=BddSettings()):
    from app import main as application_main

application_main.get_settings = get_settings


def after_scenario(context, scenario):
    client_manager = getattr(context, "client_manager", None)

    if client_manager is not None:
        client_manager.__exit__(None, None, None)
        context.client_manager = None
        context.client = None

    mongo_patcher = getattr(context, "mongo_patcher", None)
    if mongo_patcher is not None:
        mongo_patcher.stop()
        context.mongo_patcher = None
