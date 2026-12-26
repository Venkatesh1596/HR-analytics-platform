from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import date, datetime

# Token Schemas
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# User Schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str
    role: str = "Viewer" # Super Admin, HR Manager, HR Analyst, Recruiter, Employee, Viewer

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Department & Designation Schemas
class DepartmentOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class DesignationOut(BaseModel):
    id: int
    title: str
    department_id: int
    
    class Config:
        from_attributes = True

# Employee Schemas
class EmployeeCreate(BaseModel):
    employee_code: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[float] = None
    hire_date: date
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    salary: Optional[float] = None
    manager_id: Optional[int] = None
    status: str = "Active"
    overtime: str = "No"
    attrition: str = "No"

class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[float] = None
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    salary: Optional[float] = None
    manager_id: Optional[int] = None
    status: Optional[str] = None
    overtime: Optional[str] = None
    attrition: Optional[str] = None

class EmployeeOut(BaseModel):
    id: int
    employee_code: str
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    gender: Optional[str] = None
    age: Optional[float] = None
    hire_date: date
    department_id: Optional[int] = None
    designation_id: Optional[int] = None
    salary: Optional[float] = None
    manager_id: Optional[int] = None
    status: str
    overtime: str
    attrition: str
    created_at: datetime
    
    # We will include dept/designation nested labels via custom API responses
    class Config:
        from_attributes = True

# Attendance Schemas
class AttendanceOut(BaseModel):
    id: int
    employee_id: int
    date: date
    status: str
    check_in: Optional[str] = None
    check_out: Optional[str] = None
    duration_hours: Optional[float] = None
    
    class Config:
        from_attributes = True

# Leave Schemas
class LeaveOut(BaseModel):
    id: int
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str] = None
    status: str
    
    class Config:
        from_attributes = True

# Performance Review Schemas
class PerformanceReviewOut(BaseModel):
    id: int
    employee_id: int
    review_date: date
    performance_rating: int
    feedback: Optional[str] = None
    reviewer_id: Optional[int] = None
    
    class Config:
        from_attributes = True

# Engagement Survey Schemas
class EngagementSurveyOut(BaseModel):
    id: int
    employee_id: int
    survey_date: date
    engagement_score: float
    job_satisfaction: float
    work_life_balance: Optional[float] = None
    
    class Config:
        from_attributes = True

# Anomaly Schemas
class AnomalyRecordOut(BaseModel):
    id: int
    employee_id: int
    employee_code: Optional[str] = None
    metric_name: str
    value: float
    method_used: str
    score: Optional[float] = None
    description: str
    status: str
    detected_at: datetime
    
    class Config:
        from_attributes = True

# Audit Log Schemas
class AuditLogOut(BaseModel):
    id: int
    table_name: str
    action: str
    record_id: Optional[str] = None
    changed_by: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    timestamp: datetime
    
    class Config:
        from_attributes = True
