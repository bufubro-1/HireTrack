"""Independent SES dispatch and explicitly authorized reconciliation commands."""

import argparse
import json
import sys
import warnings
from collections import Counter

from bson import ObjectId
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import Settings
from app.ses_client import build_ses_client
from app.status_notifications import (
    SesStatusSender,
    dispatch_one,
    materialize,
    parse_cursor,
    reconcile,
    require_operator,
)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError() from None


def _arguments(argv):
    parser = _Parser(description="Run or reconcile status notification delivery.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    dispatch = commands.add_parser("dispatch", allow_abbrev=False)
    dispatch.add_argument("--max-batch", required=True, type=int)
    dispatch.add_argument("--after")
    inspect = commands.add_parser("inspect", allow_abbrev=False)
    inspect.add_argument("--event-id", required=True)
    resolve = commands.add_parser("reconcile", allow_abbrev=False)
    resolve.add_argument("--event-id", required=True)
    resolve.add_argument("--attempt-id", required=True)
    resolve.add_argument("--disposition", required=True, choices=("accepted", "failed", "retryable"))
    resolve.add_argument("--evidence-reference", required=True)
    resolve.add_argument("--message-id")
    args = parser.parse_args(argv)
    if args.command == "dispatch":
        if not 1 <= args.max_batch <= 1000:
            raise ValueError()
        parse_cursor(args.after)
    else:
        if not ObjectId.is_valid(args.event_id):
            raise ValueError()
        args.event_id = ObjectId(args.event_id)
        if args.command == "reconcile":
            if not ObjectId.is_valid(args.attempt_id):
                raise ValueError()
            args.attempt_id = ObjectId(args.attempt_id)
    return args


def _dispatch(db, sender, args, batch):
    outcomes = Counter()
    for _ in range(args.max_batch):
        status = dispatch_one(db, sender)
        if status is None:
            break
        outcomes[status] += 1
    print(json.dumps({
        "inserted": batch.inserted, "replayed": batch.replayed,
        "materialization_failures": batch.failures, "outcomes": dict(outcomes),
        "next_cursor": batch.next_cursor,
    }))
    return 1 if batch.failures else 0


def _operate(db, args):
    auth = db.command("connectionStatus").get("authInfo", {})
    if args.command == "inspect":
        require_operator(db, auth)
        event = db.notification_events.find_one(
            {"_id": args.event_id, "delivery_status": "unknown"},
            {"attempts": {"$slice": -1}},
        )
        if event is None:
            return 1
        attempt = event["attempts"][0]
        details = {
            "event_id": str(event["_id"]), "attempt_id": str(attempt["id"]),
            "delivery_status": "unknown",
        }
        if (message_id := attempt.get("message_id")) is not None:
            details["message_id"] = message_id
        print(json.dumps(details))
        return 0
    return 0 if reconcile(
        db, auth=auth, event_id=args.event_id, attempt_id=args.attempt_id,
        disposition=args.disposition, evidence_reference=args.evidence_reference,
        message_id=args.message_id,
    ) else 1


def main(argv: list[str] | None = None) -> int:
    client = None
    stage = "config"
    try:
        args = _arguments(argv)
        settings = Settings()
        sender = None
        if args.command == "dispatch":
            if not settings.notification_dispatch_enabled:
                print("Status notification dispatch is disabled.")
                return 0
            if not settings.ses_region or not settings.ses_sender_email or not settings.notification_synthetic_recipients:
                raise ValueError()
        if settings.mongodb_uri is None:
            raise ValueError()
        stage = "client"
        if args.command == "dispatch":
            try:
                sender = SesStatusSender(
                    build_ses_client(settings.ses_region), settings.ses_sender_email,
                    allowed_recipients=[
                        value.strip() for value in settings.notification_synthetic_recipients.split(",")
                    ],
                )
            except Exception:
                raise ValueError() from None
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            client = MongoClient(
                settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=2000,
                connectTimeoutMS=2000, socketTimeoutMS=5000, timeoutMS=10000,
            )
        db = client[settings.mongodb_database]
        if sender is None:
            stage = "operate"
            return _operate(db, args)
        stage = "materialize"
        batch = materialize(db, max_batch=args.max_batch, after=args.after)
        stage = "dispatch"
        return _dispatch(db, sender, args, batch)
    except (ValueError, OSError, Warning, PyMongoError) as error:
        # Fixed labels only: exception text can carry URIs, recipients or server detail.
        code = getattr(error, "code", None) if isinstance(error, PyMongoError) else None
        label = f" stage={stage} error={type(error).__name__}" + (f" code={code}" if isinstance(code, int) else "")
        print(f"Status notification command unavailable; verify inputs and privileges.{label}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
