import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def client(db_path):
    # The `with` block runs the startup code that creates the schema.
    with TestClient(create_app(db_path)) as client:
        yield client


def make_note(client, title="Shopping", text="Milk"):
    response = client.post("/notes", json={"title": title, "text": text})
    assert response.status_code == 201
    return response.json()


def test_list_is_empty_at_start(client):
    response = client.get("/notes")
    assert response.status_code == 200
    assert response.json() == []


def test_list_returns_notes_in_creation_order(client):
    first = make_note(client, title="First")
    second = make_note(client, title="Second")
    assert client.get("/notes").json() == [first, second]


def test_create(client):
    note = make_note(client, title="  Shopping  ", text="Milk")
    assert note["id"] == 1
    assert note["title"] == "Shopping"
    assert note["text"] == "Milk"
    assert note["created_at"]


def test_create_without_text(client):
    response = client.post("/notes", json={"title": "Empty"})
    assert response.status_code == 201
    assert response.json()["text"] == ""


INVALID_BODIES = [
    {},
    {"text": "no title"},
    {"title": "", "text": ""},
    {"title": "   ", "text": ""},
    {"title": "x" * 201, "text": ""},
    {"title": "ok", "text": "x" * 10_001},
    {"title": 5, "text": ""},
    {"title": "ok", "text": None},
    {"title": "ok", "text": "", "id": 99},
]


@pytest.mark.parametrize("body", INVALID_BODIES)
def test_create_rejects_invalid_input(client, body):
    assert client.post("/notes", json=body).status_code == 422
    assert client.get("/notes").json() == []


@pytest.mark.parametrize(
    "body",
    [
        r'{"title": "\ud800", "text": ""}',
        r'{"title": "ok", "text": "\ud800"}',
        r'{"title": "ok", "\ud800": 1}',
        '{"title": NaN}',
        "not json",
    ],
)
def test_unencodable_or_broken_body_is_rejected(client, body):
    note = make_note(client)
    headers = {"Content-Type": "application/json"}
    for method, url in [("POST", "/notes"), ("PUT", f"/notes/{note['id']}")]:
        response = client.request(method, url, content=body, headers=headers)
        assert response.status_code == 422
        assert response.json()["detail"]
    assert client.get("/notes").json() == [note]


def test_get(client):
    note = make_note(client)
    response = client.get(f"/notes/{note['id']}")
    assert response.status_code == 200
    assert response.json() == note


def test_update(client):
    note = make_note(client)
    response = client.put(f"/notes/{note['id']}", json={"title": "New", "text": "Bread"})
    assert response.status_code == 200
    expected = {**note, "title": "New", "text": "Bread"}  # id and created_at stay
    assert response.json() == expected
    assert client.get(f"/notes/{note['id']}").json() == expected


@pytest.mark.parametrize("body", [*INVALID_BODIES, {"title": "text is missing"}])
def test_update_rejects_invalid_input(client, body):
    note = make_note(client)
    assert client.put(f"/notes/{note['id']}", json=body).status_code == 422
    assert client.get(f"/notes/{note['id']}").json() == note


def test_delete(client):
    note = make_note(client)
    other = make_note(client, title="Keep me")
    response = client.delete(f"/notes/{note['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/notes").json() == [other]


def test_deleted_id_is_not_reused(client):
    note = make_note(client)
    client.delete(f"/notes/{note['id']}")
    assert make_note(client)["id"] > note["id"]


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
@pytest.mark.parametrize(
    "note_id, expected",
    [("999", 404), ("0", 422), ("abc", 422), (str(2**63), 422)],
)
def test_missing_or_invalid_id(client, method, note_id, expected):
    body = {"title": "t", "text": ""} if method == "PUT" else None
    response = client.request(method, f"/notes/{note_id}", json=body)
    assert response.status_code == expected


def test_notes_survive_restart(db_path):
    with TestClient(create_app(db_path)) as client:
        note = make_note(client)
    with TestClient(create_app(db_path)) as client:
        assert client.get("/notes").json() == [note]
