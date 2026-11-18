"""Guard for opt-in tests that write to a real MongoDB (#86 / #138).

The guard parses the URI without connecting or resolving names, and accepts only one
unauthenticated loopback seed. Multi-host URIs are rejected outright: ``urlsplit``
reports only the first host, while PyMongo would contact every seed.
"""

import pytest
from pymongo.errors import InvalidURI
from pymongo.uri_parser import parse_uri

LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
_REJECTION = "Integration test requires an unauthenticated localhost-only MongoDB URI"


def require_isolated_local_mongo_uri(uri: str) -> None:
    """Fail the calling test unless ``uri`` names a single local MongoDB seed."""
    if not uri.startswith("mongodb://") or "#" in uri:
        pytest.fail(_REJECTION)
    try:
        parsed = parse_uri(uri)
    except (InvalidURI, ValueError):
        pytest.fail(_REJECTION)
    nodelist = parsed["nodelist"]
    if (
        len(nodelist) != 1
        or nodelist[0][0] not in LOOPBACK_HOSTS
        or parsed["username"] is not None
        or parsed["password"] is not None
        or parsed["database"] is not None
        or parsed["collection"] is not None
        or len(parsed["options"]) != 0
    ):
        pytest.fail(_REJECTION)
