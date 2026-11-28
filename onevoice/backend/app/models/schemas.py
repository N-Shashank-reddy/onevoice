from typing import Any, Optional
from pydantic import BaseModel, Field

LANGS = {"te-en", "en"}


class MessageRequest(BaseModel):
    session_id: Optional[str] = None
    text: str = Field(default="", max_length=500)
    language: str = "te-en"
    input_mode: str = "text"  # text | voice


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    language: str = "te-en"


class ValidateSelectionRequest(BaseModel):
    provider: str
    plan_id: str
    subscriber_ref: str


class PrepareRequest(BaseModel):
    """No amount field on purpose - the backend looks the amount up from the plan."""
    session_id: str
    explicit_confirm: bool = False  # True only when the user tapped the on-screen confirm button


class DemoPaymentRequest(BaseModel):
    transaction_id: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    extra: Optional[dict[str, Any]] = None
