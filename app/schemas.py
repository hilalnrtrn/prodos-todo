"""API'nin aldığı ve döndürdüğü veri şekilleri (Pydantic)."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import DEFAULT_PRIORITY

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Priority = Literal["low", "medium", "high"]


class TaskCreate(BaseModel):
    title: Title
    # Gönderilmezse "medium": alanı bilmeyen eski istemciler de çalışır.
    priority: Priority = DEFAULT_PRIORITY


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    done: bool
    priority: Priority
    created_at: datetime
