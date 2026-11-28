from pydantic import BaseModel, Field
from typing import Optional

class OblivionVaultConfig(BaseModel):
    enabled: bool = True
    auto_shred_timeout_sec: int = Field(default=30, ge=5)
    memory_zeroize: bool = True
    algorithm: str = 'AES-256-GCM'
