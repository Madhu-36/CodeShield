from pydantic import BaseModel, Field

class HexagonQuote(BaseModel):
    device_id: str
    npu_dsp_firmware: str = 'v75.1'
    quote_signature: str
    attestation_valid: bool = True
