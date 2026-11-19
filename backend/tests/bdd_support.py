"""Settings for an isolated Behave process."""

from app.config import Settings


class BddSettings(Settings):
    """Use explicit synthetic values instead of environment and dotenv sources."""

    @classmethod
    def settings_customise_sources(
        cls, settings_cls, init_settings, env_settings, dotenv_settings, file_secret_settings
    ):
        return (init_settings,)


def bdd_settings(**overrides):
    from tests.application_support import synthetic_settings

    return synthetic_settings(settings_class=BddSettings, **overrides)
