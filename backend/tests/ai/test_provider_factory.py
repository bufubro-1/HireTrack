"""#99 / #142: the provider factory turns settings into the worker's provider, and refuses safely.

Offline: no request is made and no real key is used. The factory has no mock option, selects nothing by
default and its errors name settings only, never a value.
"""

import socket

import httpx
import pytest
from pydantic import SecretStr

from app.ai.gemini import GeminiProvider
from app.ai.gemini_transport import HttpxTransport
from app.ai.provider import MockProvider, ensure_provider_allowed
from app.ai.provider_factory import ProviderConfigurationError, build_provider
from app.config import Settings
from app.worker_policy import INITIAL_MVP_POLICY, WorkerPolicy

KEY = "synthetic-test-key-0123456789"
GENERATION = "synthetic-generation-model"
EMBEDDING = "synthetic-embedding-model"
VALID = {
    "ai_provider": "gemini",
    "gemini_api_key": SecretStr(KEY),
    "gemini_model_id": GENERATION,
    "gemini_embedding_model_id": EMBEDDING,
}
ENV_NAMES = {
    "ai_provider": "AI_PROVIDER",
    "gemini_api_key": "GEMINI_API_KEY",
    "gemini_model_id": "GEMINI_MODEL_ID",
    "gemini_embedding_model_id": "GEMINI_EMBEDDING_MODEL_ID",
}


def settings_with(**overrides):
    # Explicit values win over the process environment, so the test cannot be bent by ambient settings.
    return Settings(_env_file=None, **{**VALID, **overrides})


# --- the settings --------------------------------------------------------------------------------


def test_nothing_is_selected_by_default(monkeypatch):
    for name in ENV_NAMES.values():
        monkeypatch.delenv(name, raising=False)
    settings = Settings(_env_file=None)  # the real defaults, nothing passed in
    assert settings.ai_provider is None and settings.gemini_api_key is None
    assert settings.gemini_model_id is None and settings.gemini_embedding_model_id is None
    with pytest.raises(ProviderConfigurationError):
        build_provider(settings)


def test_the_settings_are_read_from_these_environment_names(monkeypatch):
    for name, value in (
        ("AI_PROVIDER", "gemini"),
        ("GEMINI_API_KEY", KEY),
        ("GEMINI_MODEL_ID", GENERATION),
        ("GEMINI_EMBEDDING_MODEL_ID", EMBEDDING),
    ):
        monkeypatch.setenv(name, value)
    settings = Settings(_env_file=None)
    assert settings.ai_provider == "gemini" and settings.gemini_api_key.get_secret_value() == KEY
    assert (settings.gemini_model_id, settings.gemini_embedding_model_id) == (GENERATION, EMBEDDING)


def test_the_settings_accept_any_text_so_a_wrong_worker_value_cannot_stop_the_api():
    """Validation lives in the factory; the API process shares Settings but does not use these fields."""

    settings = Settings(_env_file=None, ai_provider="mock", gemini_model_id="a b/c", gemini_embedding_model_id="x" * 500)
    assert settings.ai_provider == "mock"  # refused later, by name, by build_provider


def test_the_key_never_appears_in_a_representation_of_the_settings():
    settings = settings_with()
    assert KEY not in repr(settings) and KEY not in str(settings) and KEY not in repr(settings.model_dump())


# --- building the provider -----------------------------------------------------------------------


def test_a_complete_configuration_builds_a_gemini_provider_for_the_policy():
    provider = build_provider(settings_with())
    assert isinstance(provider, GeminiProvider) and not isinstance(provider, MockProvider)
    assert provider.model_version == GENERATION and provider.embedding_model_version == EMBEDDING
    assert provider.timeout_seconds == INITIAL_MVP_POLICY.provider_timeout_seconds == 45.0
    assert provider.allows_real_data is False
    ensure_provider_allowed(provider, real_data=False)


def test_the_timeout_comes_from_the_policy_it_is_given():
    policy = WorkerPolicy(lease_seconds=180, max_lease_seconds=600, max_attempts=3, provider_timeout_seconds=30.0)
    assert build_provider(settings_with(), policy=policy).timeout_seconds == 30.0


def test_a_dictionary_is_not_a_policy():
    with pytest.raises(TypeError):
        build_provider(settings_with(), policy={"provider_timeout_seconds": 45})


def test_the_transport_is_the_httpx_transport_holding_the_key_as_a_secret():
    seen = []

    def factory(*, api_key):
        seen.append(api_key)
        return HttpxTransport(api_key=api_key)

    provider = build_provider(settings_with(), transport_factory=factory)
    (api_key,) = seen
    assert isinstance(api_key, SecretStr) and api_key.get_secret_value() == KEY
    assert isinstance(provider._transport, HttpxTransport)
    assert KEY not in repr(provider) and KEY not in repr(provider._transport)


def test_building_makes_no_request_and_resolves_no_name(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("building the provider touched the network")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    build_provider(settings_with())


def test_the_built_provider_calls_the_configured_models_with_the_key_in_the_header():
    requests = []

    def handler(request):
        requests.append(request)
        # a stream, like a network response (the transport reads the raw stream)
        return httpx.Response(200, stream=httpx.ByteStream(b'{"embedding": {"values": [0.5, 0.25]}}'))

    def factory(*, api_key):
        return HttpxTransport(
            api_key=api_key,
            client_factory=lambda timeout: httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=timeout),
        )

    provider = build_provider(settings_with(), transport_factory=factory)
    from app.ai.schemas import CandidateProfile

    profile = CandidateProfile(skills=["python"], experience=[], education=[], total_experience_years=1)
    assert provider.embed(profile) == [0.5, 0.25]
    (request,) = requests
    assert request.url.path == f"/v1beta/models/{EMBEDDING}:embedContent"
    assert request.headers["x-goog-api-key"] == KEY and "key=" not in str(request.url)


# --- refusing ------------------------------------------------------------------------------------


def only_ever_named(error, *names):
    """The message holds exactly these setting names (whole names, not substrings) and no value."""

    text = str(error)
    import re

    assert set(re.findall(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b", text)) == set(names), text
    assert KEY not in text and GENERATION not in text and EMBEDDING not in text


@pytest.mark.parametrize("field", sorted(ENV_NAMES))
def test_each_missing_setting_is_named_and_nothing_else(field):
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(**{field: None}))
    only_ever_named(caught.value, ENV_NAMES[field])
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


def test_every_missing_setting_is_named_together():
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(Settings(_env_file=None, ai_provider=None, gemini_api_key=None, gemini_model_id=None,
                                gemini_embedding_model_id=None))
    only_ever_named(caught.value, *ENV_NAMES.values())


def test_an_empty_key_counts_as_missing():
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(gemini_api_key=SecretStr("")))
    only_ever_named(caught.value, "GEMINI_API_KEY")


@pytest.mark.parametrize("key", ["has space", "new\nline", "x" * 201, "ünï-key", "key,with,commas", "tab\t"])
def test_a_key_the_transport_would_refuse_is_named_but_never_shown(key):
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(gemini_api_key=SecretStr(key)))
    only_ever_named(caught.value, "GEMINI_API_KEY")
    assert key not in str(caught.value) and key not in repr(caught.value) and caught.value.__cause__ is None


@pytest.mark.parametrize("name", ["mock", "MockProvider", "Gemini", "gemini ", "openai", "none"])
def test_any_provider_name_but_gemini_is_refused_by_name(name):
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(ai_provider=name))
    only_ever_named(caught.value, "AI_PROVIDER")
    assert name not in str(caught.value)  # the refused value is never repeated


@pytest.mark.parametrize("model", ["a b", "models/x", "x:generateContent", "x?key=1", "../x", "x" * 121, "ünï", "x\n"])
@pytest.mark.parametrize("field", ["gemini_model_id", "gemini_embedding_model_id"])
def test_a_model_id_that_is_not_path_safe_is_refused_by_name(field, model):
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(**{field: model}))
    only_ever_named(caught.value, ENV_NAMES[field])
    assert model not in str(caught.value)


def test_one_run_names_every_invalid_setting_together():
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(ai_provider="mock", gemini_api_key=SecretStr("has space"),
                                     gemini_model_id="a b", gemini_embedding_model_id="x/y"))
    only_ever_named(caught.value, *ENV_NAMES.values())
    assert "invalid" in str(caught.value) and "missing" not in str(caught.value)


def test_missing_and_invalid_settings_are_reported_together():
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(ai_provider=None, gemini_model_id="a b"))
    assert str(caught.value) == "AI provider configuration: missing AI_PROVIDER; invalid GEMINI_MODEL_ID"


def test_a_settings_object_without_the_fields_is_all_missing():
    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(object())
    only_ever_named(caught.value, *ENV_NAMES.values())


def test_a_failing_transport_factory_cannot_leak_through_the_error():
    def broken(*, api_key):
        raise ValueError(f"cannot use {api_key.get_secret_value()}")

    with pytest.raises(ProviderConfigurationError) as caught:
        build_provider(settings_with(), transport_factory=broken)
    only_ever_named(caught.value, "GEMINI_API_KEY")
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


def test_there_is_no_fallback_to_the_mock_provider(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("the mock provider was built")

    monkeypatch.setattr("app.ai.provider.MockProvider.__init__", forbidden)
    with pytest.raises(ProviderConfigurationError):
        build_provider(settings_with(ai_provider=None))
    assert isinstance(build_provider(settings_with()), GeminiProvider)
