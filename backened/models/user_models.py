from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from enum import Enum
import re

class UserRole(str, Enum):
    ADMIN = "admin"
    STUDENT = "student"
    TEACHER = "teacher"
    PARENT = "parent"

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    phone: Optional[str] = None
    address: Optional[str] = None

    @validator('first_name', 'last_name')
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Name is required')
        if len(v.strip()) < 2:
            raise ValueError('Name must be at least 2 characters')
        return v.strip()

class UserCreate(UserBase):
    password: str
    role: UserRole

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters')
        return v

class UserResponse(UserBase):
    id: int
    role: str
    is_active: bool

    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: str
    password: str
    role: str

class ParentDetails(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    relationship: str = "Parent"

class StudentWithParentCreate(BaseModel):
    # Student details
    email: str
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    address: Optional[str] = None
    grade_level: str
    date_of_birth: Optional[str] = None
    emergency_contact: Optional[str] = None
    
    # Parent details
    parent_email: str
    parent_password: str
    parent_first_name: str
    parent_last_name: str
    parent_phone: Optional[str] = None
    parent_address: Optional[str] = None
    parent_occupation: Optional[str] = None
    relationship: str = "Parent"