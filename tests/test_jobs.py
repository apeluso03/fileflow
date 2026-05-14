import io

import pytest

CSV_CONTENT = b"city,population\nNew York,8336817\nLos Angeles,3979576\n"


@pytest.fixture
def job_id(client, auth_headers):
    resp = client.post(
        "/upload",
        files={"file": ("cities.csv", io.BytesIO(CSV_CONTENT), "text/csv")},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    return resp.json()["job_id"]


def test_get_job(client, auth_headers, job_id):
    resp = client.get(f"/jobs/{job_id}", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == job_id
    assert data["filename"] == "cities.csv"
    assert data["status"] in ("pending", "processing", "done", "failed")


def test_get_job_done_has_result(client, auth_headers, job_id):
    resp = client.get(f"/jobs/{job_id}", headers=auth_headers)
    data = resp.json()
    # With task_always_eager=True the job processes synchronously
    if data["status"] == "done":
        result = data["result"]
        assert "row_count" in result
        assert "column_names" in result
        assert result["row_count"] == 2


def test_list_jobs(client, auth_headers, job_id):
    resp = client.get("/jobs", headers=auth_headers)
    assert resp.status_code == 200
    jobs = resp.json()
    assert isinstance(jobs, list)
    ids = [j["id"] for j in jobs]
    assert job_id in ids


def test_delete_job(client, auth_headers, job_id):
    resp = client.delete(f"/jobs/{job_id}", headers=auth_headers)
    assert resp.status_code == 204

    # Confirm gone
    resp = client.get(f"/jobs/{job_id}", headers=auth_headers)
    assert resp.status_code == 404


def test_get_job_not_found(client, auth_headers):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = client.get(f"/jobs/{fake_id}", headers=auth_headers)
    assert resp.status_code == 404


def test_cannot_access_other_keys_job(client, db, job_id):
    import secrets
    from app.models import ApiKey

    other_key = secrets.token_hex(32)
    db.add(ApiKey(key=other_key, name="other"))
    db.commit()

    resp = client.get(f"/jobs/{job_id}", headers={"X-API-Key": other_key})
    assert resp.status_code == 404
