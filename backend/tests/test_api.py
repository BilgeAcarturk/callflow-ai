
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database import get_db
from app.models import Tenant, Job, WorkflowAction


@pytest.fixture
def api_client(test_db):
    def override_get_db():
        with test_db() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)

    try:
        yield client
    finally:
        client.close()
        app.dependency_overrides.clear()


def create_api_test_job(test_db, tenant_name, with_action=False):
    with test_db.begin() as db:
        tenant = db.scalar(
            select(Tenant).where(Tenant.name == tenant_name)
        )

        if tenant is None:
            tenant = Tenant(name=tenant_name)
            db.add(tenant)
            db.flush()

        job = Job(
            tenant_id=tenant.id,
            recording_id=f"API-TEST-{uuid.uuid4()}",
            status="pending",
            next_step="workflow",
        )
        db.add(job)
        db.flush()

        if with_action:
            db.add(
                WorkflowAction(
                    job_id=job.id,
                    tenant_id=tenant.id,
                    action_type="complaint",
                    idempotency_key=str(uuid.uuid4()),
                    request_body={
                        "call_id": job.recording_id,
                        "summary": "Test complaint",
                    },
                    status="pending",
                )
            )

        return job.id


def test_returns_workflow_actions(api_client, test_db):
    job_id = create_api_test_job(
        test_db, "callflow", with_action=True
    )

    response = api_client.get(f"/jobs/{job_id}/actions")

    assert response.status_code == 200
    assert len(response.json()["actions"]) == 1
    assert response.json()["actions"][0]["type"] == "complaint"


def test_other_tenant_is_not_accessible(api_client, test_db):
    job_id = create_api_test_job(
        test_db,
        f"other-tenant-{uuid.uuid4()}",
        with_action=True,
    )

    actions_response = api_client.get(
        f"/jobs/{job_id}/actions"
    )
    job_response = api_client.get(f"/jobs/{job_id}")

    assert actions_response.status_code == 404
    assert job_response.status_code == 404


def test_returns_empty_actions(api_client, test_db):
    job_id = create_api_test_job(test_db, "callflow")

    response = api_client.get(f"/jobs/{job_id}/actions")

    assert response.status_code == 200
    assert response.json() == {
        "job_id": job_id,
        "actions": [],
    }
