from typing import Optional
from pydantic import BaseModel, Field


class ClarifyRequest(BaseModel):
    session_id: Optional[str] = None
    machine_type: str
    selected_generation: str
    question: str
    brand: Optional[str] = None
    model: Optional[str] = None
    use_oem_library: bool = True
    active_sources: Optional[list[str]] = None
    history: list[dict[str, str]] = Field(default_factory=list)
