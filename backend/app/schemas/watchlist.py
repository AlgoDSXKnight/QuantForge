from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class WatchlistItemCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=40)
    exchange: str = Field(default="NSE", min_length=1, max_length=20)
    notes: str | None = Field(default=None, max_length=255)

    @field_validator("symbol", "exchange")
    @classmethod
    def normalize_upper(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class WatchlistItemResponse(BaseModel):
    id: int
    watchlist_id: int
    symbol: str
    exchange: str
    notes: str | None
    added_at: datetime

    model_config = {"from_attributes": True}


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Watchlist name cannot be empty.")
        return cleaned


class WatchlistResponse(BaseModel):
    id: int
    name: str
    user_id: int
    created_at: datetime
    items: list[WatchlistItemResponse] = []

    model_config = {"from_attributes": True}
