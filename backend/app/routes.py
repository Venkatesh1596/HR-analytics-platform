from fastapi import APIRouter, Depends, HTTPException, status, Query, File, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date, datetime
import io
import os
import tempfile
import pandas as pd
from fastapi.responses import StreamingResponse, FileResponse
from app.etl import run_etl
from app.database import get_db
from app.models import (
    User, Employee, Department, Designation, Attendance,
    Leave, PerformanceReview, EngagementSurvey, AnomalyRecord, AuditLog
)
from app.schemas import (
    UserCreate, UserOut, Token, EmployeeCreate, EmployeeUpdate, EmployeeOut,
    DepartmentOut, DesignationOut, AnomalyRecordOut, AuditLogOut
)
from app.auth import (
    verify_password, get_password_hash, create_access_token,
    create_refresh_token, get_current_user, RoleChecker
)
from app.analytics import (
    get_summary_statistics, get_correlation_matrix,
    get_behavioral_segmentation, run_multivariate_anomaly_detection,
    get_forecasts, get_cohort_retention, get_employee_dataframe
)
import jwt
from jwt import PyJWTError
from app.config import settings

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

router = APIRouter()

# --- AUTHENTICATION ---

@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user_in.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = User(
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/auth/login", response_model=Token)
def login(username: str = Query(...), password: str = Query(...), db: Session = Depends(get_db)):
    # Note: Using Query to handle simple login params, we will support OAuth2 format too
    user = db.query(User).filter(User.email == username).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.email})
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }

@router.post("/auth/refresh", response_model=Token)
def refresh_token(refresh_token: str = Query(...), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        token_type = payload.get("type")
        if email is None or token_type != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
    except PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
        
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
        
    access_token = create_access_token(data={"sub": user.email, "role": user.role})
    new_refresh = create_refresh_token(data={"sub": user.email})
    return {
        "access_token": access_token,
        "refresh_token": new_refresh,
        "token_type": "bearer"
    }

@router.get("/auth/me", response_model=UserOut)
def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user


# --- EMPLOYEE DIRECTORY CRUD ---

@router.get("/employees")
def list_employees(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    search: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    designation_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    attrition: Optional[str] = Query(None),
    sort_by: str = Query("employee_code"),
    sort_desc: bool = Query(False),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Employee)
    
    # Filtering
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if designation_id:
        query = query.filter(Employee.designation_id == designation_id)
    if status:
        query = query.filter(Employee.status == status)
    if attrition:
        query = query.filter(Employee.attrition == attrition)
        
    # Searching
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Employee.employee_code.ilike(search_filter)) |
            (Employee.first_name.ilike(search_filter)) |
            (Employee.last_name.ilike(search_filter)) |
            (Employee.email.ilike(search_filter))
        )
        
    # Sorting
    if hasattr(Employee, sort_by):
        col = getattr(Employee, sort_by)
        if sort_desc:
            query = query.order_by(col.desc())
        else:
            query = query.order_by(col.asc())
            
    # Pagination
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    
    # Format Response with relations
    records = []
    for item in items:
        dept = db.query(Department).filter(Department.id == item.department_id).first()
        desg = db.query(Designation).filter(Designation.id == item.designation_id).first()
        
        # Latest review
        latest_review = db.query(PerformanceReview).filter(PerformanceReview.employee_id == item.id).order_by(PerformanceReview.review_date.desc()).first()
        latest_survey = db.query(EngagementSurvey).filter(EngagementSurvey.employee_id == item.id).order_by(EngagementSurvey.survey_date.desc()).first()
        
        records.append({
            "id": item.id,
            "employee_code": item.employee_code,
            "first_name": item.first_name,
            "last_name": item.last_name,
            "email": item.email,
            "phone": item.phone,
            "gender": item.gender,
            "age": item.age,
            "hire_date": item.hire_date,
            "salary": item.salary,
            "status": item.status,
            "overtime": item.overtime,
            "attrition": item.attrition,
            "department": dept.name if dept else "N/A",
            "job_role": desg.title if desg else "N/A",
            "performance_rating": latest_review.performance_rating if latest_review else None,
            "engagement_score": latest_survey.engagement_score if latest_survey else None,
            "job_satisfaction": latest_survey.job_satisfaction if latest_survey else None
        })
        
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": records
    }

@router.post("/employees", status_code=status.HTTP_201_CREATED)
def create_employee(
    emp_in: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["Super Admin", "HR Manager"]))
):
    db_emp = db.query(Employee).filter(Employee.employee_code == emp_in.employee_code).first()
    if db_emp:
        raise HTTPException(status_code=400, detail="Employee code already exists")
        
    emp = Employee(**emp_in.dict())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    
    # Audit log
    log = AuditLog(
        table_name="employees",
        action="INSERT",
        record_id=str(emp.id),
        changed_by=current_user.email,
        new_value=str(emp_in.dict())
    )
    db.add(log)
    db.commit()
    
    return emp

@router.get("/employees/{id}")
def get_employee(id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    emp = db.query(Employee).filter(Employee.id == id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    dept = db.query(Department).filter(Department.id == emp.department_id).first()
    desg = db.query(Designation).filter(Designation.id == emp.designation_id).first()
    manager = db.query(Employee).filter(Employee.id == emp.manager_id).first() if emp.manager_id else None
    
    reviews = db.query(PerformanceReview).filter(PerformanceReview.employee_id == emp.id).order_by(PerformanceReview.review_date.desc()).all()
    surveys = db.query(EngagementSurvey).filter(EngagementSurvey.employee_id == emp.id).order_by(EngagementSurvey.survey_date.desc()).all()
    trainings = db.query(Attendance).filter(Attendance.employee_id == emp.id).limit(10).all() # sample attendance
    
    return {
        "employee": emp,
        "department": dept.name if dept else "N/A",
        "job_role": desg.title if desg else "N/A",
        "manager_name": f"{manager.first_name} {manager.last_name}" if manager else "N/A",
        "reviews": reviews,
        "surveys": surveys
    }

@router.put("/employees/{id}")
def update_employee(
    id: int,
    emp_in: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["Super Admin", "HR Manager"]))
):
    emp = db.query(Employee).filter(Employee.id == id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    old_val = str(emp.__dict__)
    
    # Update fields
    for field, value in emp_in.dict(exclude_unset=True).items():
        setattr(emp, field, value)
        
    db.commit()
    db.refresh(emp)
    
    # Audit Log
    log = AuditLog(
        table_name="employees",
        action="UPDATE",
        record_id=str(emp.id),
        changed_by=current_user.email,
        old_value=old_val,
        new_value=str(emp.__dict__)
    )
    db.add(log)
    db.commit()
    
    return emp

@router.delete("/employees/{id}")
def delete_employee(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["Super Admin"]))
):
    emp = db.query(Employee).filter(Employee.id == id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Nullify self-referential and reviewer foreign keys before deleting
    db.query(Employee).filter(Employee.manager_id == id).update({Employee.manager_id: None})
    db.query(PerformanceReview).filter(PerformanceReview.reviewer_id == id).update({PerformanceReview.reviewer_id: None})
    db.delete(emp)
    db.commit()
    
    log = AuditLog(
        table_name="employees",
        action="DELETE",
        record_id=str(id),
        changed_by=current_user.email
    )
    db.add(log)
    db.commit()
    return {"message": "Employee deleted successfully"}


# --- DEPARTMENTS & DESIGNATIONS ---

@router.get("/departments", response_model=List[DepartmentOut])
def get_departments(db: Session = Depends(get_db)):
    return db.query(Department).all()

@router.get("/designations", response_model=List[DesignationOut])
def get_designations(db: Session = Depends(get_db)):
    return db.query(Designation).all()


# --- ANALYTICS ENDPOINTS ---

@router.get("/analytics/summary")
def get_executive_summary(db: Session = Depends(get_db)):
    df = get_employee_dataframe(db)
    if df.empty:
        return {}
        
    total = len(df)
    active = len(df[df["status"] == "Active"])
    terminated = len(df[df["status"] == "Inactive"])
    
    attrition_rate = (terminated / total * 100) if total > 0 else 0.0
    avg_salary = df["salary"].mean()
    avg_perf = df["performance_rating"].mean()
    avg_eng = df["engagement_score"].mean()
    avg_sat = df["job_satisfaction"].mean()
    
    # Department distribution
    dept_counts = df["department"].value_counts().to_dict()
    
    # Attrition by department
    dept_attrition = {}
    for dept in df["department"].unique():
        dept_df = df[df["department"] == dept]
        dept_total = len(dept_df)
        dept_term = len(dept_df[dept_df["status"] == "Inactive"])
        dept_attrition[dept] = round((dept_term / dept_total * 100), 1) if dept_total > 0 else 0.0
        
    return {
        "total_employees": total,
        "active_employees": active,
        "attrition_rate": round(attrition_rate, 2),
        "average_salary": round(avg_salary, 2),
        "average_performance": round(avg_perf, 2),
        "average_engagement": round(avg_eng, 2),
        "average_satisfaction": round(avg_sat, 2),
        "departments": dept_counts,
        "department_attrition": dept_attrition
    }

@router.get("/analytics/eda")
def get_eda_details(db: Session = Depends(get_db)):
    df = get_employee_dataframe(db)
    if df.empty:
        return {}
        
    # Salary brackets
    salary_bins = [0, 40000, 60000, 80000, 100000, 150000, 300000]
    salary_labels = ["<$40k", "$40k-$60k", "$60k-$80k", "$80k-$100k", "$100k-$150k", "$150k+"]
    salary_dist = pd.cut(df["salary"], bins=salary_bins, labels=salary_labels).value_counts().to_dict()
    
    # Age brackets
    age_bins = [18, 25, 35, 45, 55, 65, 75]
    age_labels = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    age_dist = pd.cut(df["age"], bins=age_bins, labels=age_labels).value_counts().to_dict()
    
    # Correlation Heatmap
    corr = get_correlation_matrix(db)
    
    return {
        "salary_distribution": salary_dist,
        "age_distribution": age_dist,
        "correlation": corr
    }

@router.get("/analytics/segmentation")
def get_segmentation(db: Session = Depends(get_db)):
    return get_behavioral_segmentation(db)

@router.get("/analytics/anomalies", response_model=List[AnomalyRecordOut])
def get_anomalies(db: Session = Depends(get_db)):
    rows = db.query(AnomalyRecord, Employee.employee_code).join(
        Employee, AnomalyRecord.employee_id == Employee.id
    ).order_by(AnomalyRecord.detected_at.desc()).all()
    results = []
    for rec, emp_code in rows:
        results.append(AnomalyRecordOut(
            id=rec.id,
            employee_id=rec.employee_id,
            employee_code=emp_code,
            metric_name=rec.metric_name,
            value=rec.value,
            method_used=rec.method_used,
            score=rec.score,
            description=rec.description,
            status=rec.status,
            detected_at=rec.detected_at,
        ))
    return results

@router.post("/analytics/anomalies/detect")
def trigger_anomaly_detection(db: Session = Depends(get_db), current_user: User = Depends(RoleChecker(["Super Admin", "HR Manager"]))):
    # Run multivariate Isolation Forest detection
    multivariate_anoms = run_multivariate_anomaly_detection(db)
    
    # Insert new anomalies into database
    added_count = 0
    for anom in multivariate_anoms:
        # Check if already logged
        emp = db.query(Employee).filter(Employee.employee_code == anom["employee_code"]).first()
        if emp:
            exists = db.query(AnomalyRecord).filter(
                AnomalyRecord.employee_id == emp.id,
                AnomalyRecord.method_used == "Isolation Forest"
            ).first()
            if not exists:
                rec = AnomalyRecord(
                    employee_id=emp.id,
                    metric_name="Multivariate Features",
                    value=float(anom["salary"]),
                    method_used="Isolation Forest",
                    score=1.0,
                    description=anom["description"],
                    status="Unresolved"
                )
                db.add(rec)
                added_count += 1
                
    db.commit()
    return {"message": f"Isolation Forest anomaly detection completed. Logged {added_count} new anomalies."}

@router.get("/analytics/forecasting")
def get_forecast_trends(db: Session = Depends(get_db)):
    return get_forecasts(db)

@router.get("/analytics/retention")
def get_retention(db: Session = Depends(get_db)):
    return get_cohort_retention(db)


# --- REPORT EXPORTS ---

@router.get("/reports/export")
def export_report(
    format: str = Query("csv"), # csv, excel, pdf
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    df = get_employee_dataframe(db)
    if df.empty:
        raise HTTPException(status_code=400, detail="No data available for export")
        
    # Remove nested IDs from direct export
    export_df = df.drop(columns=["id", "employee_id", "manager_id"], errors="ignore")
    
    if format == "csv":
        stream = io.StringIO()
        export_df.to_csv(stream, index=False)
        response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=hr_master_dataset.csv"
        return response
        
    elif format == "excel":
        # Create Excel file with multiple tabs (Data, KPI Summary)
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
            export_df.to_excel(writer, sheet_name="Employee Data", index=False)
            
            # Add KPI Sheet
            kpis = get_executive_summary(db)
            kpi_df = pd.DataFrame([
                {"Metric": "Total Employees", "Value": kpis.get("total_employees")},
                {"Metric": "Active Employees", "Value": kpis.get("active_employees")},
                {"Metric": "Attrition Rate (%)", "Value": kpis.get("attrition_rate")},
                {"Metric": "Average Salary ($)", "Value": kpis.get("average_salary")},
                {"Metric": "Average Engagement (0-100)", "Value": kpis.get("average_engagement")},
                {"Metric": "Average Satisfaction (1-5)", "Value": kpis.get("average_satisfaction")},
            ])
            kpi_df.to_excel(writer, sheet_name="Executive Summary", index=False)
            
        buffer.seek(0)
        response = StreamingResponse(buffer, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response.headers["Content-Disposition"] = "attachment; filename=hr_analytics_report.xlsx"
        return response
        
    elif format == "pdf":
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        story = []
        
        styles = getSampleStyleSheet()
        # Create custom stylesheet modifications
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=colors.HexColor('#1A365D'),
            spaceAfter=15
        )
        body_style = ParagraphStyle(
            'BodyStyle',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=10
        )
        
        # Title
        story.append(Paragraph("HR Analytics & Turnover Prediction Executive Report", title_style))
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", body_style))
        story.append(Spacer(1, 15))
        
        # Metrics Table
        kpis = get_executive_summary(db)
        data = [
            [Paragraph("<b>Metric</b>", body_style), Paragraph("<b>Value</b>", body_style)],
            ["Total Employees", str(kpis.get("total_employees"))],
            ["Active Employees", str(kpis.get("active_employees"))],
            ["Attrition Rate", f"{kpis.get('attrition_rate')}%"],
            ["Average Salary", f"${kpis.get('average_salary'):,.2f}"],
            ["Average Engagement", f"{kpis.get('average_engagement')}/100"],
            ["Average Job Satisfaction", f"{kpis.get('average_satisfaction')}/5.0"],
        ]
        
        t = Table(data, colWidths=[200, 200])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2B6CB0')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#F7FAFC'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ]))
        
        story.append(Paragraph("<b>Key Performance Indicators</b>", styles['Heading2']))
        story.append(t)
        story.append(Spacer(1, 20))
        
        # Department Attrition Table
        dept_data = [[Paragraph("<b>Department</b>", body_style), Paragraph("<b>Attrition Rate</b>", body_style)]]
        for dept, rate in kpis.get("department_attrition", {}).items():
            dept_data.append([dept, f"{rate}%"])
            
        td = Table(dept_data, colWidths=[200, 200])
        td.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#319795')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#F7FAFC'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ]))
        
        story.append(Paragraph("<b>Department Turnover Rates</b>", styles['Heading2']))
        story.append(td)
        
        # Build Document
        doc.build(story)
        buffer.seek(0)
        
        response = StreamingResponse(buffer, media_type="application/pdf")
        response.headers["Content-Disposition"] = "attachment; filename=hr_executive_report.pdf"
        return response
        
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Supported formats: csv, excel, pdf")

@router.post("/analytics/upload")
def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["Super Admin", "HR Manager"]))
):
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only Excel (.xlsx) files are supported")
        
    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx") as tmp:
            tmp.write(file.file.read())
            temp_file_path = tmp.name
            
        # Run ETL on the newly uploaded dataset
        run_etl(db, temp_file_path)
            
        new_count = db.query(Employee).count()
        return {
            "message": "Dataset uploaded and seeded successfully!",
            "records_imported": new_count
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process dataset: {str(e)}")
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)

