"""Pydantic request/response schemas for the news API."""
from datetime import datetime

from pydantic import BaseModel, Field


class NewsRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=200)
    language: str | None = Field(default=None, max_length=50)


class Source(BaseModel):
    title: str
    url: str
    source: str
    published_at: str | None = None


class KeyPoint(BaseModel):
    text: str
    source_indices: list[int] = []
    support: float | None = None  # lexical overlap with cited articles, 0..1
    weak_support: bool = False


class NewsDigest(BaseModel):
    topic: str
    summary: str
    key_points: list[KeyPoint]
    sources: list[Source]
    generated_at: datetime
    cached: bool = False
