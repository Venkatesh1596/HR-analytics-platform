from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, default="Viewer", nullable=False) # Super Admin, HR Manager, HR Analyst, Recruiter, Employee, Viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Department(Base):
    __tablename__ = "departments"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    
    employees = relationship("Employee", back_populates="department")

class Designation(Base):
    __tablename__ = "designations"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    
    employees = relationship("Employee", back_populates="designation")

class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String, unique=True, index=True, nullable=False) # e.g. EMP0001
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)
    gender = Column(String, nullable=True)
    age = Column(Float, nullable=True)
    hire_date = Column(Date, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    designation_id = Column(Integer, ForeignKey("designations.id"), nullable=True)
    salary = Column(Float, nullable=True)
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    status = Column(String, default="Active", nullable=False) # Active, Inactive
    overtime = Column(String, default="No", nullable=False) # Yes, No
    attrition = Column(String, default="No", nullable=False) # Yes, No
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    department = relationship("Department", back_populates="employees")
    designation = relationship("Designation", back_populates="employees")
    
    attendance = relationship("Attendance", back_populates="employee", cascade="all, delete-orphan")
    leaves = relationship("Leave", back_populates="employee", cascade="all, delete-orphan")
    performance_reviews = relationship("PerformanceReview", back_populates="employee", cascade="all, delete-orphan", foreign_keys="[PerformanceReview.employee_id]")
    trainings = relationship("EmployeeTraining", back_populates="employee", cascade="all, delete-orphan")
    surveys = relationship("EngagementSurvey", back_populates="employee", cascade="all, delete-orphan")
    promotions = relationship("PromotionHistory", back_populates="employee", cascade="all, delete-orphan")
    anomalies = relationship("AnomalyRecord", back_populates="employee", cascade="all, delete-orphan")

class Attendance(Base):
    __tablename__ = "attendance"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    status = Column(String, nullable=False) # Present, Absent, Late, Half-Day
    check_in = Column(String, nullable=True)
    check_out = Column(String, nullable=True)
    duration_hours = Column(Float, nullable=True)
    
    employee = relationship("Employee", back_populates="attendance")

class Leave(Base):
    __tablename__ = "leaves"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type = Column(String, nullable=False) # Sick, Casual, Annual, Unpaid
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(String, default="Pending", nullable=False) # Pending, Approved, Rejected
    
    employee = relationship("Employee", back_populates="leaves")

class PerformanceReview(Base):
    __tablename__ = "performance_reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    review_date = Column(Date, nullable=False)
    performance_rating = Column(Integer, nullable=False) # 1 to 5 scale
    feedback = Column(Text, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    
    employee = relationship("Employee", back_populates="performance_reviews", foreign_keys=[employee_id])

class TrainingProgram(Base):
    __tablename__ = "training_programs"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    duration_hours = Column(Float, nullable=True)
    
    employee_trainings = relationship("EmployeeTraining", back_populates="program", cascade="all, delete-orphan")

class EmployeeTraining(Base):
    __tablename__ = "employee_trainings"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    training_id = Column(Integer, ForeignKey("training_programs.id"), nullable=False)
    status = Column(String, default="Enrolled", nullable=False) # Enrolled, In Progress, Completed, Failed
    score = Column(Float, nullable=True)
    completion_date = Column(Date, nullable=True)
    
    employee = relationship("Employee", back_populates="trainings")
    program = relationship("TrainingProgram", back_populates="employee_trainings")

class EngagementSurvey(Base):
    __tablename__ = "engagement_surveys"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    survey_date = Column(Date, nullable=False)
    engagement_score = Column(Float, nullable=False) # 0 to 100
    job_satisfaction = Column(Float, nullable=False) # 1 to 5
    work_life_balance = Column(Float, nullable=True) # 1 to 5
    
    employee = relationship("Employee", back_populates="surveys")

class PromotionHistory(Base):
    __tablename__ = "promotion_history"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    old_designation_id = Column(Integer, ForeignKey("designations.id"), nullable=True)
    new_designation_id = Column(Integer, ForeignKey("designations.id"), nullable=False)
    old_salary = Column(Float, nullable=True)
    new_salary = Column(Float, nullable=False)
    promotion_date = Column(Date, nullable=False)
    
    employee = relationship("Employee", back_populates="promotions")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    table_name = Column(String, nullable=False)
    action = Column(String, nullable=False) # INSERT, UPDATE, DELETE, CLEANSE, ETL
    record_id = Column(String, nullable=True)
    changed_by = Column(String, nullable=True) # Username or system process
    old_value = Column(Text, nullable=True) # JSON or descriptive text
    new_value = Column(Text, nullable=True) # JSON or descriptive text
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

class AnomalyRecord(Base):
    __tablename__ = "anomaly_records"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    metric_name = Column(String, nullable=False) # e.g. Salary, Engagement_Score, Overtime_Hours
    value = Column(Float, nullable=False)
    method_used = Column(String, nullable=False) # IQR, Z-Score, Isolation Forest, Business Rule
    score = Column(Float, nullable=True)
    description = Column(Text, nullable=False)
    status = Column(String, default="Unresolved", nullable=False) # Unresolved, Investigated, False Positive, Resolved
    detected_at = Column(DateTime(timezone=True), server_default=func.now())
    
    employee = relationship("Employee", back_populates="anomalies")
