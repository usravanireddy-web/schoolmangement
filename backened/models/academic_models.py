from pydantic import BaseModel
from typing import Optional
from datetime import date

class GradeBase(BaseModel):
    student_id: int
    subject: str
    grade: str
    grade_type: str  # exam, test, quiz
    max_marks: Optional[float] = 100
    obtained_marks: Optional[float] = None

class GradeResponse(GradeBase):
    id: int
    created_at: str

class AttendanceBase(BaseModel):
    student_id: int
    date: date
    status: str  # present, absent, late
    subject: Optional[str] = None

class AttendanceResponse(AttendanceBase):
    id: int
    student_name: str