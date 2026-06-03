"""Тело POST-запроса: только опциональные поля, без «Field required»."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import SearchRequest
from app.query_parse import parse_search_input


class SearchBody(BaseModel):
    model_config = ConfigDict(extra="ignore")

    query: str | None = None
    brand: str | None = None
    model: str | None = None
    year: int | None = Field(None, ge=1950, le=2030)
    part_name: str | None = None
    city: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SearchBody:
        cleaned: dict[str, Any] = {}
        for key in ("query", "brand", "model", "part_name", "city"):
            val = data.get(key)
            if val is None:
                continue
            if isinstance(val, str):
                val = val.strip()
                if not val:
                    continue
            cleaned[key] = val
        if "year" in data and data["year"] not in (None, ""):
            cleaned["year"] = int(data["year"])
        return cls(**cleaned)

    def to_search_request(self) -> SearchRequest:
        return parse_search_input(
            query=self.query,
            brand=self.brand,
            model=self.model,
            year=self.year,
            part_name=self.part_name,
            city=self.city,
        )
