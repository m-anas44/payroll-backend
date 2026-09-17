from datetime import datetime, timezone

from beanie import Document, Insert, Replace, Save, SaveChanges, Update, before_event
from pydantic import ConfigDict, Field


class Base(Document):
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), alias="createdAt"
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), alias="updatedAt"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        extra="ignore",
        arbitrary_types_allowed=True,
    )


@before_event(Insert)
async def set_created_at(self):
    now = datetime.now(timezone.utc)
    self.created_at = now
    self.updated_at = now


@before_event(Update, Save, Replace, SaveChanges)
async def set_updated_at(self):
    self.updated_at = datetime.now(timezone.utc)
