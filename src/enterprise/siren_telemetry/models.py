from pydantic import BaseModel, Field


class SecuritySignal(BaseModel):
    """Structured security telemetry event emitted by CodeShield guards."""

    event_type: str
    source_module: str
    timestamp: float
    detail: str = ""


class PostureState(BaseModel):
    """Current workstation security posture derived from correlated signals."""

    posture: str
    window_score: int = Field(ge=0)
    active_signals: int = Field(ge=0)
    lockdown_active: bool
