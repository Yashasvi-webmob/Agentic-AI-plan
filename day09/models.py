from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Literal

SEVERITIES = ["sev1", "sev2", "sev3", "sev4"]


class Incident(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service: str = Field(..., min_length=1)
    severity: Literal[*SEVERITIES]
    started_at: datetime | None
    customer_impact: bool
    error_rate_pct: float | None = Field(ge=0, le=100)
    owner: str | None
