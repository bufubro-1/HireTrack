"""Unit tests for semantic matching configuration settings (#100)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_semantic_matching_settings_default_off(monkeypatch):
    for key in (
        "SEMANTIC_MATCHING_ENABLED",
        "ATLAS_VECTOR_INDEX_NAME",
        "ATLAS_VECTOR_INDEX_VERSION",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = Settings(_env_file=None)
    assert settings.semantic_matching_enabled is False
    assert settings.atlas_vector_index_name is None
    assert settings.atlas_vector_index_version is None


def test_empty_semantic_matching_env_strings_become_none(monkeypatch):
    monkeypatch.setenv("SEMANTIC_MATCHING_ENABLED", "false")
    monkeypatch.setenv("ATLAS_VECTOR_INDEX_NAME", "")
    monkeypatch.setenv("ATLAS_VECTOR_INDEX_VERSION", "   ")

    settings = Settings(_env_file=None)
    assert settings.semantic_matching_enabled is False
    assert settings.atlas_vector_index_name is None
    assert settings.atlas_vector_index_version is None


def test_valid_semantic_matching_env_vars_parse_cleanly(monkeypatch):
    monkeypatch.setenv("SEMANTIC_MATCHING_ENABLED", "true")
    monkeypatch.setenv("ATLAS_VECTOR_INDEX_NAME", "ai_embeddings_vector_v1")
    monkeypatch.setenv("ATLAS_VECTOR_INDEX_VERSION", "idx-v1.0:synthetic")

    settings = Settings(_env_file=None)
    assert settings.semantic_matching_enabled is True
    assert settings.atlas_vector_index_name == "ai_embeddings_vector_v1"
    assert settings.atlas_vector_index_version == "idx-v1.0:synthetic"


@pytest.mark.parametrize("env_var", ["ATLAS_VECTOR_INDEX_NAME", "ATLAS_VECTOR_INDEX_VERSION"])
@pytest.mark.parametrize("bad_value", ["bad space", "slash/name", "x" * 129, "semi;colon"])
def test_malformed_semantic_matching_index_values_fail_validation(monkeypatch, env_var, bad_value):
    for key in ("ATLAS_VECTOR_INDEX_NAME", "ATLAS_VECTOR_INDEX_VERSION"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv(env_var, bad_value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
