from pydantic import BaseModel, Field
from typing import List

class PolarisTraceEvent(BaseModel):
    pid: int
    syscall: str
    target_path: Optional[str] = None
    severity: str = 'LOW'
    blocked: bool = False
