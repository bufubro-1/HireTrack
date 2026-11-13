"""HTTP workflow fixtures with real signed identities and synthetic records."""

from contextlib import contextmanager

from bson import ObjectId

from tests.application_support import application_environment, submit


@contextmanager
def workflow_environment(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        response = submit(client, job_id)
        assert response.status_code == 201
        yield client, db, ObjectId(response.json()["application"]["id"])
