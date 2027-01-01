# Notes API

A small REST API for notes, built with Python 3.12, FastAPI and SQLite.
It needs no external services and has no authentication.

## Install

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

The API listens on http://127.0.0.1:8000, with interactive docs at http://127.0.0.1:8000/docs.

The database is `notes.db` in the directory you start the server from, created on startup.
Set the `NOTES_DB` environment variable to use another file.

## Test

```bash
pytest
```

Each test uses its own temporary database, so your `notes.db` is not touched.

## Endpoints

| Method | Path          | Description    | Success |
|--------|---------------|----------------|---------|
| GET    | `/notes`      | List all notes | 200     |
| GET    | `/notes/{id}` | Get one note   | 200     |
| POST   | `/notes`      | Create a note  | 201     |
| PUT    | `/notes/{id}` | Replace a note | 200     |
| DELETE | `/notes/{id}` | Delete a note  | 204     |

A missing note returns 404 and invalid input returns 422.

A note looks like this:

```json
{"id": 1, "title": "Shopping", "text": "Milk", "created_at": "2026-12-31T15:11:00.000000Z"}
```

- `title`: required, 1-200 characters after trimming spaces.
- `text`: up to 10,000 characters. Optional in POST (defaults to empty), required in PUT.
- `id` and `created_at` are set by the server. Unknown fields are rejected.

```bash
curl -X POST http://127.0.0.1:8000/notes \
     -H "Content-Type: application/json" \
     -d '{"title": "Shopping", "text": "Milk"}'
```

## Layout

- `app/main.py`: routes
- `app/models.py`: Pydantic models
- `app/database.py`: data access with plain SQL
- `tests/test_notes.py`: tests
