from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class PreferenceBase(BaseModel):
    acct_no: str
    no_hp: str
    email: str
    kanal_preferensi: str          # 'email' | 'sms' | 'whatsapp'
    status_langganan: int           # 1=active, 0=inactive
    kode_segmen: Optional[str] = None
    segment_id: Optional[UUID] = None


class PreferenceCreate(PreferenceBase):
    cif: str


class PreferenceUpdate(PreferenceBase):
    pass


class PreferenceResponse(PreferenceBase):
    cif: str

    class Config:
        from_attributes = True
