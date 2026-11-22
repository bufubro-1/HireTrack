"""Operator-only initial administrator provisioning (DEL-08-01 / #84)."""

import argparse
from datetime import UTC, datetime
from getpass import GetPassWarning, getpass
from hashlib import sha256
import sys
import warnings

import bcrypt
from bson import ObjectId
from pydantic import ValidationError
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config import Settings
from app.user_identity import UserCreate, UserDataConflict, UserIndexError, normalize_email, prepare_user_indexes

BOOTSTRAP_ADMIN_ID = ObjectId(sha256(b"HireTrack.initial-administrator.v1").digest()[:12])


class BootstrapConflict(Exception):
    """The database cannot receive another initial administrator."""


class CommandInputError(Exception):
    """Invalid invocation or unsafe password input."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes rejected arguments, which may contain secrets.
        raise CommandInputError() from None


def provision_administrator(database, *, email: str, display_name: str, password: str) -> ObjectId:
    user = UserCreate(email=email, display_name=display_name, password=password, roles=["administrator"])
    if not database.write_concern.acknowledged:
        raise ValueError("Acknowledged database writes required")
    collection = database.internal_users
    if collection.find_one({"$or": [{"_id": BOOTSTRAP_ADMIN_ID}, {"roles": "administrator"}]}, {"_id": 1}):
        raise BootstrapConflict() from None
    prepare_user_indexes(collection)
    now = datetime.now(UTC)
    document = {
        "_id": BOOTSTRAP_ADMIN_ID,
        "email": normalize_email(user.email),
        "display_name": user.display_name,
        "password_hash": bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode(),
        "roles": ["administrator"],
        "active": True,
        "created_at": now,
        "updated_at": now,
        "_audit": [{"id": ObjectId(), "actor_type": "management_command", "actor_id": "bootstrap_admin", "action": "user.bootstrapped", "occurred_at": now}],
    }
    try:
        collection.insert_one(document)
    except DuplicateKeyError:
        raise BootstrapConflict() from None
    return BOOTSTRAP_ADMIN_ID


def main(argv: list[str] | None = None) -> int:
    client = None
    try:
        parser = _Parser(description="Prepare the internal email index or provision the first administrator.", allow_abbrev=False)
        parser.add_argument("--email")
        parser.add_argument("--display-name")
        parser.add_argument("--prepare-indexes-only", action="store_true")
        args = parser.parse_args(argv)
        if args.prepare_indexes_only:
            if args.email is not None or args.display_name is not None:
                raise CommandInputError()
        else:
            if args.email is None or args.display_name is None or not sys.stdin.isatty():
                raise CommandInputError()
            with warnings.catch_warnings():
                warnings.simplefilter("error", GetPassWarning)
                password = getpass("Administrator password: ")
                confirmation = getpass("Confirm administrator password: ")
            if password != confirmation:
                raise CommandInputError()
            # Validate before even opening the database or preparing indexes.
            UserCreate(email=args.email, display_name=args.display_name, password=password, roles=["administrator"])
        try:
            settings = Settings()
        except ValidationError:
            raise ValueError("Bootstrap configuration unavailable") from None
        if settings.mongodb_uri is None:
            print("Bootstrap configuration unavailable.", file=sys.stderr)
            return 4
        with warnings.catch_warnings():
            # The driver can warn with raw URI values and then ignore them.
            # Reject those configurations without emitting their contents.
            warnings.simplefilter("error")
            client = MongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=2000, connectTimeoutMS=2000, socketTimeoutMS=2000, timeoutMS=5000)
        database = client[settings.mongodb_database]
        if args.prepare_indexes_only:
            prepare_user_indexes(database.internal_users)
            print("Internal user indexes ready.")
        else:
            provision_administrator(database, email=args.email, display_name=args.display_name, password=password)
            print("Initial administrator created.")
        return 0
    except KeyboardInterrupt:
        print("Bootstrap interrupted; verify account state before retrying.", file=sys.stderr)
        return 130
    except (CommandInputError, EOFError, GetPassWarning, ValidationError):
        print("Invalid bootstrap input; use --help and a secure terminal.", file=sys.stderr)
        return 2
    except (BootstrapConflict, UserDataConflict, DuplicateKeyError):
        print("Bootstrap refused: existing account or conflicting identity data.", file=sys.stderr)
        return 3
    except (UserIndexError, PyMongoError, ValueError, OSError, Warning):
        print("Bootstrap unavailable: verify configuration, database and index privileges. Verify account state before retrying.", file=sys.stderr)
        return 4
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
