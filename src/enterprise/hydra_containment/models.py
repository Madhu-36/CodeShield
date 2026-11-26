from pydantic import BaseModel, Field

class HydraContainmentConfig(BaseModel):
    enabled: bool = True
    max_memory_mb: int = Field(default=512, ge=64)
    cpu_quota_pct: float = Field(default=50.0, ge=1.0, le=100.0)
    network_isolated: bool = True
