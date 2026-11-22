"""Explicit operator check/setup; no account provisioning or destructive repair."""

import argparse
import sys
import warnings

from pydantic import ValidationError
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config import Settings
from app.runtime_indexes import (
    RuntimeIndexError,
    prepare_audit_indexes,
    prepare_runtime_indexes,
    verify_audit_indexes,
    verify_runtime_indexes,
)
from app.user_identity import UserDataConflict, UserIndexError


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse otherwise echoes arbitrary rejected input, which may be private.
        raise ValueError() from None


def main(argv: list[str] | None = None) -> int:
    client = None
    try:
        parser = _Parser(description="Check or prepare the fixed runtime indexes.", allow_abbrev=False)
        parser.add_argument("--audit", action="store_true", help="Operate only on the canonical audit index.")
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--check", action="store_true")
        mode.add_argument("--prepare", action="store_true")
        try:
            args = parser.parse_args(argv)
        except ValueError:
            print("Invalid index setup input; use --help.", file=sys.stderr)
            return 2
        settings = Settings()
        if settings.mongodb_uri is None:
            raise ValueError()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            client = MongoClient(
                settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=2000,
                connectTimeoutMS=2000, socketTimeoutMS=5000, timeoutMS=10000,
            )
        database = client[settings.mongodb_database]
        if args.audit:
            (prepare_audit_indexes if args.prepare else verify_audit_indexes)(database)
        else:
            (prepare_runtime_indexes if args.prepare else verify_runtime_indexes)(database)
        print("Runtime indexes prepared and verified." if args.prepare else "Runtime indexes verified.")
        return 0
    except (UserDataConflict, DuplicateKeyError):
        print("Index setup refused: conflicting identity or indexed data; no data repaired.", file=sys.stderr)
        return 3
    except (RuntimeIndexError, UserIndexError, ValidationError, PyMongoError, ValueError, OSError, Warning):
        print("Runtime indexes unavailable: verify configuration, definitions and privileges. Verify index state before retrying.", file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        print("Index setup interrupted; verify index state before retrying.", file=sys.stderr)
        return 130
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
