from app.models.request import RequestStatus


async def test_api_flow(client):
    # create
    r = await client.post("/api/requests", json={"text": "hello"})
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "queued"
    rid = body["id"]

    # enqueue был вызван
    assert client.fake_arq.jobs and client.fake_arq.jobs[0][0] == "process_request"

    # get by id
    r = await client.get(f"/api/requests/{rid}")
    assert r.status_code == 200
    assert r.json()["id"] == rid

    # list
    r = await client.get("/api/requests")
    assert r.status_code == 200
    data = r.json()
    assert data["total"] >= 1
    assert any(i["id"] == rid for i in data["items"])

    # filter by status
    r = await client.get("/api/requests", params={"status": "queued"})
    assert r.status_code == 200
    assert all(i["status"] == "queued" for i in r.json()["items"])

    # invalid status -> 422
    r = await client.get("/api/requests", params={"status": "bogus"})
    assert r.status_code == 422

    # invalid payload -> 422
    r = await client.post("/api/requests", json={"text": ""})
    assert r.status_code == 422

    # not found -> 404
    r = await client.get("/api/requests/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404

    # invalid transition -> 409
    r = await client.patch(f"/api/requests/{rid}/status", params={"target": "done"})
    assert r.status_code == 409


async def test_patch_valid_transitions(client):
    r = await client.post("/api/requests", json={"text": "flow"})
    rid = r.json()["id"]

    r = await client.patch(f"/api/requests/{rid}/status", params={"target": "processing"})
    assert r.status_code == 200
    assert r.json()["status"] == "processing"

    r = await client.patch(f"/api/requests/{rid}/status", params={"target": "done"})
    assert r.status_code == 200
    assert r.json()["status"] == "done"

    # done -> processing = 409
    r = await client.patch(f"/api/requests/{rid}/status", params={"target": "processing"})
    assert r.status_code == 409