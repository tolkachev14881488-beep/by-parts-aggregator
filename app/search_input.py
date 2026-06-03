from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from app.models import SearchRequest
from app.query_parse import ParsedQuery, parse_natural_query


class SearchInput(BaseModel):
    """API body: either one free-text query or structured fields."""

    query: str | None = Field(
        None,
        min_length=3,
        examples=["опель астра g 2012 клапанная крышка"],
    )
    brand: str | None = Field(None, min_length=1)
    model: str | None = Field(None, min_length=1)
    year: int | None = Field(None, ge=1950, le=2030)
    part_name: str | None = Field(None, min_length=2)
    city: str | None = Field(None, examples=["Гомель"])

    @model_validator(mode="after")
    def check_fields(self) -> SearchInput:
        has_query = bool(self.query and self.query.strip())
        has_structured = bool(self.brand and self.model and self.part_name)
        if not has_query and not has_structured:
            raise ValueError(
                "Укажите query (одной строкой) или brand, model и part_name"
            )
        return self

    def to_search_request(self) -> SearchRequest:
        from app.query_parse import parse_search_input

        return parse_search_input(
            query=self.query,
            brand=self.brand,
            model=self.model,
            year=self.year,
            part_name=self.part_name,
            city=self.city,
        )

    def parsed_preview(self) -> ParsedQuery | None:
        if self.query and self.query.strip():
            return parse_natural_query(self.query.strip(), city=self.city)
        return None
