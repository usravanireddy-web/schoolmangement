from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

class AnnouncementBase(BaseModel):
    title: str
    content: str
    target_audience: str  # all, students, parents, teachers

class AnnouncementResponse(AnnouncementBase):
    id: int
    created_by: int
    created_at: datetime
    author_name: str

class EventBase(BaseModel):
    title: str
    description: Optional[str] = None
    event_date: date
    event_time: Optional[str] = None
    event_type: str  # meeting, holiday, exam, event

class EventResponse(EventBase):
    id: int
    created_by: int
    created_at: datetime

class FeeBase(BaseModel):
    student_id: int
    amount: float
    due_date: date
    fee_type: str  # tuition, transport, exam, other

class FeeResponse(FeeBase):
    id: int
    paid: bool
    paid_date: Optional[date]
    student_name: str