"""Request and response shapes."""

from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints


def check_utf8(value: str) -> str:
    # JSON allows unpaired surrogates like "\ud800", but SQLite cannot store them.
    try:
        value.encode()
    except UnicodeEncodeError:
        raise ValueError("must be valid Unicode") from None
    return value


Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    AfterValidator(check_utf8),
]
Text = Annotated[str, StringConstraints(max_length=10_000), AfterValidator(check_utf8)]


class NoteCreate(BaseModel):
    # Reject unknown fields, so a typo or an attempt to set `id` is not silently ignored.
    model_config = ConfigDict(extra="forbid")

    title: Title
    text: Text = ""


class NoteUpdate(NoteCreate):
    # PUT replaces the note, so `text` is required: leaving it out must not erase it.
    text: Text


class Note(BaseModel):
    id: int
    title: str
    text: str
    created_at: datetime
