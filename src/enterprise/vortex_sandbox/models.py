from pydantic import BaseModel, Field

class VortexGasConfig(BaseModel):
    max_gas_limit: int = Field(default=1000000, ge=1000)
    max_memory_pages: int = Field(default=256, ge=16)
    deterministic_clock: bool = True
