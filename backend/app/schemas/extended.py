from pydantic import BaseModel


class VaultAddRequest(BaseModel):
    service: str
    username: str
    password: str


class VaultUnlockRequest(BaseModel):
    entry_id: int
    master_password: str


class BlockIPRequest(BaseModel):
    ip: str
    reason: str = "automated threat response"


class DarkWebRequest(BaseModel):
    email: str
