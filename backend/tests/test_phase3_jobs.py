from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient

from app.tasks.jobs import run_sample_job_body


@dataclass
class FakeTaskResult:
    id: str = "celery-test-task"


class InlineSampleTask:
    def delay(self, job_id: int, steps: int, should_fail: bool) -> FakeTaskResult:
        run_sample_job_body(
            job_id,
            steps=steps,
            should_fail=should_fail,
            sleep_seconds=0,
        )
        return FakeTaskResult()


def test_jobs_require_authentication(client: TestClient) -> None:
    response = client.get("/api/jobs")

    assert response.status_code == 401


def test_sample_job_can_progress_and_complete(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import jobs as jobs_api

    monkeypatch.setattr(jobs_api, "run_sample_job", InlineSampleTask())

    response = client.post("/api/jobs/sample", headers=csrf_headers, json={"steps": 2})

    assert response.status_code == 202
    body = response.json()
    assert body["type"] == "sample"
    assert body["status"] == "succeeded"
    assert body["progress_percent"] == 100
    assert body["celery_task_id"] == "celery-test-task"

    list_response = client.get("/api/jobs")
    assert list_response.status_code == 200
    jobs = list_response.json()["jobs"]
    assert len(jobs) == 1
    assert jobs[0]["message"] == "Sample job completed"

    events_response = client.get(f"/api/jobs/{body['id']}/events")
    assert events_response.status_code == 200
    assert "event: job" in events_response.text
    assert '"status":"succeeded"' in events_response.text
    assert "Sample job completed" in events_response.text


def test_sample_job_can_fail_durably(
    client: TestClient,
    csrf_headers: dict[str, str],
    monkeypatch,
) -> None:
    from app.api import jobs as jobs_api

    monkeypatch.setattr(jobs_api, "run_sample_job", InlineSampleTask())

    response = client.post(
        "/api/jobs/sample",
        headers=csrf_headers,
        json={"steps": 1, "should_fail": True},
    )

    assert response.status_code == 202
    job_id = response.json()["id"]

    detail_response = client.get(f"/api/jobs/{job_id}")
    assert detail_response.status_code == 200
    body = detail_response.json()
    assert body["status"] == "failed"
    assert body["progress_percent"] == 90
    assert body["failure_details"] == {
        "reason": "Requested failure for job infrastructure test"
    }

    events_response = client.get(f"/api/jobs/{job_id}/events")
    assert '"status":"failed"' in events_response.text
    assert "Sample job failed by request" in events_response.text
