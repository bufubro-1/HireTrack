"""Acceptance test for UC-07: administrator role management."""

from tests.test_recruitment_read import PASSWORD, make_client

import pytest
import mongomock
import bcrypt
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from pymongo.errors import OperationFailure


def _admin_headers(client):
    response = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def _new_user():
    return {"email": "new@example.com", "display_name": "Synthetic User", "password": PASSWORD, "roles": ["recruiter"]}


def test_uc07_user_creation_uses_prepared_index_without_setup_privileges(monkeypatch):
    client, db, _ = make_client(monkeypatch, "administrator")
    db.internal_users.create_index("email", unique=True, name="uq_internal_users_email")

    def deny_index_creation(*args, **kwargs):
        raise OperationFailure("synthetic privileged driver detail", code=13)

    monkeypatch.setattr(db.internal_users, "create_index", deny_index_creation)
    with client:
        response = client.post("/v1/users", json=_new_user(), headers=_admin_headers(client))
    assert response.status_code == 201
    assert db.internal_users.count_documents({"email": "new@example.com"}) == 1


def test_uc07_user_creation_refuses_missing_index_without_creating_it(monkeypatch):
    client, db, _ = make_client(monkeypatch, "administrator")
    db.internal_users.drop_indexes()
    with client:
        response = client.post("/v1/users", json=_new_user(), headers=_admin_headers(client))
    assert response.status_code == 503
    assert db.internal_users.count_documents({}) == 1
    assert "uq_internal_users_email" not in db.internal_users.index_information()


@pytest.mark.parametrize("options", [{}, {"unique": True, "sparse": True}, {"unique": True, "partialFilterExpression": {"active": True}}])
def test_uc07_user_creation_refuses_incompatible_index(monkeypatch, options):
    client, db, _ = make_client(monkeypatch, "administrator")
    db.internal_users.drop_indexes()
    db.internal_users.create_index("email", name="uq_internal_users_email", **options)
    with client:
        response = client.post("/v1/users", json=_new_user(), headers=_admin_headers(client))
    assert response.status_code == 503
    assert db.internal_users.count_documents({}) == 1


def test_uc07_index_inspection_failure_is_sanitized(monkeypatch):
    client, db, _ = make_client(monkeypatch, "administrator")

    def denied():
        raise OperationFailure("synthetic-secret-driver-detail", code=13)

    monkeypatch.setattr(db.internal_users, "index_information", denied)
    with client:
        response = client.post("/v1/users", json=_new_user(), headers=_admin_headers(client))
    assert response.status_code == 503
    assert "synthetic-secret-driver-detail" not in response.text
    assert db.internal_users.count_documents({}) == 1


@pytest.mark.parametrize("emails", [["First@example.com"], ["first@example.com", "first@example.com"], ["invalid-email"], [None]])
def test_uc07_index_preparation_refuses_legacy_data_without_modifying_it(emails):
    from app.user_identity import UserDataConflict, prepare_user_indexes

    collection = mongomock.MongoClient().synthetic.internal_users
    collection.insert_many([{"email": email} for email in emails])
    before = list(collection.find())
    with pytest.raises(UserDataConflict):
        prepare_user_indexes(collection)
    assert list(collection.find()) == before
    assert "uq_internal_users_email" not in collection.index_information()


def test_uc07_index_preparation_is_repeatable_and_enforces_unique_email():
    from app.user_identity import prepare_user_indexes, verify_user_indexes
    from pymongo.errors import DuplicateKeyError

    collection = mongomock.MongoClient().synthetic.internal_users
    prepare_user_indexes(collection)
    prepare_user_indexes(collection)
    verify_user_indexes(collection)
    collection.insert_one({"email": "first@example.com"})
    with pytest.raises(DuplicateKeyError):
        collection.insert_one({"email": "first@example.com"})


def _bootstrap(db, **overrides):
    from app.bootstrap_admin import provision_administrator

    values = {"email": " First.Admin@EXAMPLE.com ", "display_name": " Synthetic Administrator ", "password": PASSWORD}
    return provision_administrator(db, **(values | overrides))


def test_uc07_bootstrap_provisions_login_compatible_administrator(monkeypatch):
    from app.config import Settings
    from app.main import create_app

    mongo = mongomock.MongoClient(tz_aware=True)
    db = mongo.synthetic_bootstrap
    user_id = _bootstrap(db)
    user = db.internal_users.find_one({"_id": user_id})
    assert user["email"] == "first.admin@example.com"
    assert user["display_name"] == "Synthetic Administrator"
    assert user["roles"] == ["administrator"] and user["active"] is True
    assert bcrypt.checkpw(PASSWORD.encode(), user["password_hash"].encode())
    assert user["created_at"] == user["updated_at"]
    event, = user["_audit"]
    assert isinstance(event["id"], ObjectId)
    assert {key: value for key, value in event.items() if key != "id"} == {
        "actor_type": "management_command", "actor_id": "bootstrap_admin",
        "action": "user.bootstrapped", "occurred_at": user["created_at"],
    }
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    settings = Settings(_env_file=None, mongodb_uri=SecretStr("mongodb://localhost"), mongodb_database=db.name, jwt_secret=SecretStr("synthetic-bootstrap-signing-key-0000000000000"))
    with TestClient(create_app(settings)) as client:
        login = client.post("/v1/auth/login", json={"email": "FIRST.ADMIN@example.com", "password": PASSWORD})
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}
        assert client.get("/v1/roles", headers=headers).status_code == 200
        assert client.post("/v1/users", headers=headers, json=_new_user()).status_code == 201


@pytest.mark.parametrize("change", [{}, {"active": False}, {"roles": ["interviewer"]}])
def test_uc07_bootstrap_repeat_never_changes_existing_account(change):
    from app.bootstrap_admin import BootstrapConflict

    db = mongomock.MongoClient().synthetic_bootstrap
    user_id = _bootstrap(db)
    if change:
        db.internal_users.update_one({"_id": user_id}, {"$set": change})
    before = list(db.internal_users.find())
    with pytest.raises(BootstrapConflict):
        _bootstrap(db, email="another@example.com", password="different-password-123")
    assert list(db.internal_users.find()) == before


@pytest.mark.parametrize("active", [True, False])
def test_uc07_bootstrap_refuses_any_existing_administrator(active):
    from app.bootstrap_admin import BootstrapConflict

    db = mongomock.MongoClient().synthetic_bootstrap
    db.internal_users.insert_one({"email": "other@example.com", "roles": ["administrator"], "active": active})
    before = list(db.internal_users.find())
    with pytest.raises(BootstrapConflict):
        _bootstrap(db)
    assert list(db.internal_users.find()) == before
    assert "uq_internal_users_email" not in db.internal_users.index_information()


def test_uc07_bootstrap_does_not_promote_an_existing_email():
    from app.bootstrap_admin import BootstrapConflict

    db = mongomock.MongoClient().synthetic_bootstrap
    db.internal_users.insert_one({"email": "first.admin@example.com", "roles": ["recruiter"], "active": True})
    before = list(db.internal_users.find())
    with pytest.raises(BootstrapConflict):
        _bootstrap(db)
    assert list(db.internal_users.find()) == before


@pytest.mark.parametrize("overrides", [{"email": "bad-email"}, {"display_name": " "}, {"password": "short"}, {"password": "é" * 37}, {"password": "x" * 73}])
def test_uc07_bootstrap_rejects_invalid_input_without_writes(overrides):
    db = mongomock.MongoClient().synthetic_bootstrap
    with pytest.raises(ValidationError):
        _bootstrap(db, **overrides)
    assert db.list_collection_names() == []


@pytest.mark.parametrize("password", ["x" * 12, "x" * 72, "é" * 36])
def test_uc07_bootstrap_accepts_password_boundaries(password):
    db = mongomock.MongoClient().synthetic_bootstrap
    _bootstrap(db, password=password)
    user = db.internal_users.find_one()
    assert bcrypt.checkpw(password.encode(), user["password_hash"].encode())


def _command_environment(monkeypatch, *, tty=True, passwords=None):
    from app import bootstrap_admin
    from app.config import Settings

    mongo = mongomock.MongoClient()
    db = mongo.synthetic_bootstrap_cli
    values = iter([PASSWORD, PASSWORD] if passwords is None else passwords)
    monkeypatch.setattr(bootstrap_admin.sys.stdin, "isatty", lambda: tty)
    monkeypatch.setattr(bootstrap_admin, "getpass", lambda prompt: next(values))
    monkeypatch.setattr(bootstrap_admin, "Settings", lambda: Settings(_env_file=None, mongodb_uri=SecretStr("mongodb://localhost"), mongodb_database=db.name))
    monkeypatch.setattr(bootstrap_admin, "MongoClient", lambda *args, **kwargs: mongo)
    return bootstrap_admin, db


_COMMAND_ARGS = ["--email", "first.admin@example.com", "--display-name", "Synthetic Administrator"]


def test_uc07_bootstrap_cli_success_repeat_and_no_secret_output(monkeypatch, capsys):
    command, db = _command_environment(monkeypatch, passwords=[PASSWORD] * 4)
    assert command.main(_COMMAND_ARGS) == 0
    before = list(db.internal_users.find())
    assert command.main(_COMMAND_ARGS) == 3
    assert list(db.internal_users.find()) == before
    output = capsys.readouterr()
    combined = output.out + output.err
    for value in (PASSWORD, "first.admin@example.com", before[0]["password_hash"]):
        assert value not in combined


@pytest.mark.parametrize("args,tty,passwords", [(_COMMAND_ARGS, False, []), (_COMMAND_ARGS, True, [PASSWORD, "different-password-123"]), (_COMMAND_ARGS, True, ["short", "short"]), (_COMMAND_ARGS + ["--password", "synthetic-hidden-secret"], True, []), ([], True, [])])
def test_uc07_bootstrap_cli_invalid_input_is_sanitized_and_has_no_writes(monkeypatch, capsys, args, tty, passwords):
    command, db = _command_environment(monkeypatch, tty=tty, passwords=passwords)
    assert command.main(args) == 2
    assert db.list_collection_names() == []
    output = capsys.readouterr()
    assert "synthetic-hidden-secret" not in output.out + output.err
    assert "short" not in output.out + output.err


def test_uc07_bootstrap_cli_index_only_needs_no_terminal_or_password(monkeypatch):
    command, db = _command_environment(monkeypatch, tty=False, passwords=[])
    assert command.main(["--prepare-indexes-only"]) == 0
    assert command.main(["--prepare-indexes-only"]) == 0
    assert db.internal_users.count_documents({}) == 0
    assert db.internal_users.index_information()["uq_internal_users_email"]["unique"] is True


@pytest.mark.parametrize("stage", ["create_index", "insert_one", "index_information", "connect"])
def test_uc07_bootstrap_cli_database_failures_are_sanitized(monkeypatch, capsys, stage):
    command, db = _command_environment(monkeypatch)

    def denied(*args, **kwargs):
        raise OperationFailure("mongodb://synthetic-user:synthetic-hidden-secret@localhost", code=13)

    if stage == "connect":
        monkeypatch.setattr(command, "MongoClient", denied)
    else:
        monkeypatch.setattr(db.internal_users, stage, denied)
    assert command.main(_COMMAND_ARGS) == 4
    assert db.internal_users.count_documents({}) == 0
    output = capsys.readouterr()
    assert "synthetic-hidden-secret" not in output.out + output.err
    assert "Traceback" not in output.out + output.err


@pytest.mark.parametrize("error,expected", [(KeyboardInterrupt, 130), (EOFError, 2)])
def test_uc07_bootstrap_cli_interruption_never_writes(monkeypatch, error, expected):
    command, db = _command_environment(monkeypatch)

    def interrupted(prompt):
        raise error()

    monkeypatch.setattr(command, "getpass", interrupted)
    assert command.main(_COMMAND_ARGS) == expected
    assert db.list_collection_names() == []


def test_uc07_bootstrap_cli_configuration_errors_have_runtime_exit_code(monkeypatch, capsys):
    from app.config import Settings

    command, db = _command_environment(monkeypatch)

    def invalid_settings():
        return Settings(_env_file=None, application_upload_secret_ttl_seconds="synthetic-hidden-secret")

    monkeypatch.setattr(command, "Settings", invalid_settings)
    assert command.main(_COMMAND_ARGS) == 4
    assert db.list_collection_names() == []
    output = capsys.readouterr()
    assert "synthetic-hidden-secret" not in output.out + output.err


def test_uc07_bootstrap_refuses_unacknowledged_writes():
    from pymongo import MongoClient

    # mongomock ignores database write_concern; use a disconnected real client.
    with MongoClient("mongodb://localhost", connect=False, w=0) as mongo:
        with pytest.raises(ValueError):
            _bootstrap(mongo.synthetic_bootstrap)


def test_uc07_bootstrap_cli_closes_connection_after_write_failure(monkeypatch):
    command, db = _command_environment(monkeypatch)
    closed = []
    monkeypatch.setattr(db.client, "close", lambda: closed.append(True))

    def denied(*args, **kwargs):
        raise OperationFailure("synthetic failure", code=13)

    monkeypatch.setattr(db.internal_users, "insert_one", denied)
    assert command.main(_COMMAND_ARGS) == 4
    assert closed == [True]


def test_uc07_bootstrap_cli_refuses_getpass_echo_fallback(monkeypatch, capsys):
    import warnings
    from getpass import GetPassWarning

    command, db = _command_environment(monkeypatch)

    def echo_fallback(prompt):
        warnings.warn("synthetic hidden password fallback", GetPassWarning)
        return PASSWORD

    monkeypatch.setattr(command, "getpass", echo_fallback)
    assert command.main(_COMMAND_ARGS) == 2
    assert db.list_collection_names() == []
    output = capsys.readouterr()
    assert PASSWORD not in output.out + output.err


@pytest.mark.parametrize("uri", ["mongodb://localhost/?tls=true&tlsCAFile=/nonexistent/synthetic-hidden-secret.pem", "mongodb://localhost/?readPreference=synthetic-hidden-secret"])
def test_uc07_bootstrap_cli_sanitizes_real_driver_configuration_errors(monkeypatch, capsys, uri):
    import warnings
    from pymongo import MongoClient
    from app.config import Settings

    command, db = _command_environment(monkeypatch)
    monkeypatch.setattr(command, "Settings", lambda: Settings(_env_file=None, mongodb_uri=SecretStr(uri), mongodb_database=db.name))
    # Parse the real URI without opening a connection or using operator secrets.
    def parse_without_database_access(*args, **kwargs):
        client = MongoClient(*args, connect=False, **kwargs)
        client.close()
        return client

    monkeypatch.setattr(command, "MongoClient", parse_without_database_access)
    with warnings.catch_warnings(record=True) as emitted:
        warnings.simplefilter("always")
        assert command.main(_COMMAND_ARGS) == 4
    assert emitted == []
    output = capsys.readouterr()
    assert "synthetic-hidden-secret" not in output.out + output.err
    assert "Traceback" not in output.out + output.err
    assert db.list_collection_names() == []


def test_uc07_administrator_can_assign_a_role_with_an_audit_record(monkeypatch) -> None:
    client, db, admin_id = make_client(monkeypatch, "administrator")
    target_id = db.internal_users.insert_one({
        "email": "synthetic-target@example.test", "roles": ["interviewer"], "active": True,
    }).inserted_id
    path = f"/v1/users/{target_id}/roles"

    with client:
        assert client.put(path, json={"roles": ["recruiter"]}).status_code == 401
        assert db.internal_users.find_one({"_id": target_id})["roles"] == ["interviewer"]
        login = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.put(
            path,
            json={"roles": ["recruiter"]},
            headers=headers,
        )

        assert response.status_code == 200
        assert response.json()["roles"] == ["recruiter"]
        stored = db.internal_users.find_one({"_id": target_id})
        assert stored["roles"] == ["recruiter"]
        assert stored["_audit"][-1]["action"] == "user.roles_updated"
        assert stored["_audit"][-1]["actor_id"] == str(admin_id)

        db.internal_users.update_one({"_id": admin_id}, {"$set": {"roles": ["recruiter"]}})
        assert client.put(path, json={"roles": ["interviewer"]}, headers=headers).status_code == 403
        assert db.internal_users.find_one({"_id": target_id}) == stored
