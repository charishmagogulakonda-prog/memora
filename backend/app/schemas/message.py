from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MessageCreate(BaseModel):
    sender: Literal["customer", "assistant"] = "customer"
    content: str = Field(min_length=1, max_length=10000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be empty")
        return value


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: Literal["customer", "assistant"]
    content: str
    created_at: datetime


class ChatTurnRead(BaseModel):
    """The submitted customer message and optional generated assistant reply."""

    customer_message: MessageRead
    assistant_message: MessageRead | None
    ai_error: str | None = None
