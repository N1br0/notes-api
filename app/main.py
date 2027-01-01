"""FastAPI application and routes."""

import json
import os
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Request, Response, status
from fastapi.exceptions import RequestValidationError

from app.database import NotesRepository
from app.models import Note, NoteCreate, NoteUpdate

# Larger numbers do not fit in a SQLite integer and would cause a server error.
NoteId = Annotated[int, Path(ge=1, le=2**63 - 1)]


def not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")


def invalid_input(request: Request, exc: RequestValidationError) -> Response:
    # The default handler echoes the rejected input back, which crashes on values
    # that cannot be written as JSON (unpaired surrogates, NaN). Leave the input out.
    errors = [{key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()]
    # json.dumps escapes non-ASCII, so a bad field name in "loc" is safe too.
    return Response(json.dumps({"detail": errors}), 422, media_type="application/json")


def create_app(db_path: str | None = None) -> FastAPI:
    repo = NotesRepository(db_path or os.environ.get("NOTES_DB", "notes.db"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        repo.create_schema()
        yield

    app = FastAPI(title="Notes API", lifespan=lifespan)
    app.add_exception_handler(RequestValidationError, invalid_input)

    @app.get("/notes", response_model=list[Note])
    def list_notes():
        return repo.list()

    @app.get("/notes/{note_id}", response_model=Note)
    def get_note(note_id: NoteId):
        note = repo.get(note_id)
        if note is None:
            raise not_found()
        return note

    @app.post("/notes", response_model=Note, status_code=status.HTTP_201_CREATED)
    def create_note(data: NoteCreate):
        return repo.create(data.title, data.text)

    @app.put("/notes/{note_id}", response_model=Note)
    def update_note(note_id: NoteId, data: NoteUpdate):
        note = repo.update(note_id, data.title, data.text)
        if note is None:
            raise not_found()
        return note

    @app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_note(note_id: NoteId):
        if not repo.delete(note_id):
            raise not_found()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


app = create_app()
