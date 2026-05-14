import io


CSV_CONTENT = b"name,age,score\nAlice,30,95.5\nBob,25,87.0\n,28,\n"


def test_upload_csv_returns_job(client, auth_headers):
    resp = client.post(
        "/upload",
        files={"file": ("data.csv", io.BytesIO(CSV_CONTENT), "text/csv")},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "job_id" in data
    assert data["status"] in ("pending", "processing", "done")
    assert "message" in data


def test_upload_no_auth_rejected(client):
    resp = client.post(
        "/upload",
        files={"file": ("data.csv", io.BytesIO(CSV_CONTENT), "text/csv")},
    )
    assert resp.status_code == 422  # missing header


def test_upload_bad_api_key_rejected(client):
    resp = client.post(
        "/upload",
        files={"file": ("data.csv", io.BytesIO(CSV_CONTENT), "text/csv")},
        headers={"X-API-Key": "invalid-key"},
    )
    assert resp.status_code == 401


def test_upload_non_csv_rejected(client, auth_headers):
    resp = client.post(
        "/upload",
        files={"file": ("report.txt", io.BytesIO(b"hello"), "text/plain")},
        headers=auth_headers,
    )
    assert resp.status_code == 400
    assert "CSV" in resp.json()["detail"]
