import time
from datetime import datetime

import pandas as pd
from pydantic import BaseModel, Field, PrivateAttr, field_validator


class Message(BaseModel):
    id: str = Field(description="32-byte hex event ID")
    pubkey: str = Field(description="Public key that published this.")
    created_at: int = Field(description=" Unix timestamp in secs")
    kind: int = Field(description="Event kind (0=metadata, 1=text, etc)")
    tags: list[tuple[str, ...]] | None = Field(default_factory=None, description="Array of tag arrays")
    content: str | None = Field(default=None, description="Event content (arbitrary string)")
    sig: str = Field(..., description="64-byte hex signature")

    _relay_url: str = PrivateAttr(default=None)
    _processed_at: int = PrivateAttr(default=time.time())
    _raw_event: str = PrivateAttr()

    def to_dict(self) -> dict[str, any]:
        dict_data = super().model_dump()
        dict_data["relay_url"] = self._relay_url
        dict_data["event_raw"] = self._raw_event

        # Transformation: Convert Unix integers to ISO strings for BigQuery TIMESTAMP fields
        if isinstance(self.created_at, int):
            dict_data["created_at"] = datetime.fromtimestamp(self.created_at).isoformat()

        if isinstance(self._processed_at, int | float):
            dict_data["processed_at"] = datetime.fromtimestamp(self._processed_at).isoformat()
        else:
            dict_data["processed_at"] = self._processed_at

        return dict_data

    # Convert to DataFrame
    @staticmethod
    def messages_to_df(messages):
        return pd.DataFrame([msg.dict() for msg in messages])

    @field_validator("id", "sig")
    @classmethod
    def validate_hex(cls, v: str, info) -> str:
        """Validate hex strings are lowercase and correct length"""
        if not v:
            raise ValueError(f"{info.field_name} cannot be empty")
        if not all(c in "0123456789abcdef" for c in v):
            raise ValueError(f"{info.field_name} must be lowercase hex")
        expected_len = 64 if info.field_name == "id" else 128
        if len(v) != expected_len:
            raise ValueError(f"{info.field_name} must be {expected_len} characters")
        return v

    @field_validator("pubkey")
    @classmethod
    def validate_pubkey(cls, v: str) -> str:
        """Validate pubkey is lowercase hex and 64 chars"""
        if len(v) != 64:
            raise ValueError("pubkey must be 64 characters")
        if not all(c in "0123456789abcdef" for c in v):
            raise ValueError("pubkey must be lowercase hex")
        return v

    @field_validator("created_at")
    @classmethod
    def validate_timestamp(cls, v: int) -> int:
        """Validate timestamp is reasonable"""
        if v < 0:
            raise ValueError("created_at must be positive")
        return v

    def to_datetime(self) -> datetime:
        """Convert created_at to datetime object"""
        return datetime.fromtimestamp(self.created_at).isoformat()

    def get_tag_values(self, tag_name: str) -> list[tuple[str, ...]]:
        """Get all tags matching a specific tag name (e.g., 'e', 'p')"""
        if not self.tags:
            return []
        return [tag for tag in self.tags if tag and tag[0] == tag_name]

    def get_referenced_events(self) -> list[str]:
        """Extract event IDs from 'e' tags"""
        if not self.tags:
            return []
        return [tag[1] for tag in self.tags if tag and tag[0] == "e" and len(tag) > 1]

    def get_referenced_pubkeys(self) -> list[str]:
        """Extract pubkeys from 'p' tags"""
        if not self.tags:
            return []
        return [tag[1] for tag in self.tags if tag and tag[0] == "p" and len(tag) > 1]
