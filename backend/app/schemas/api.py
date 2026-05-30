from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    mode: str
    context_used: str = ""


class USBEventIn(BaseModel):
    action: str
    vendor: str = "unknown"
    product: str = "unknown"
    serial: str = "unknown"
    device_path: str = ""
    risk_score: int = 0
    risk_level: str = "low"
    ai_analysis: str = ""


class HardwareEventIn(BaseModel):
    device_type: str
    action: str
    device_name: str = "unknown"
    risk_level: str = "low"
    metadata_json: str = "{}"


class SeedRequest(BaseModel):
    days: int = 30
    clear_existing: bool = False


class SimulateRequest(BaseModel):
    attack_type: str


class IntelIPRequest(BaseModel):
    ip: str


class IntelEmailRequest(BaseModel):
    email: str


class IntelCVERequest(BaseModel):
    cve_id: str
