# cd backend
# python -m app.main
# cd frontend
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
# npm run dev 



import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.models import (
    User, Department, Designation, Employee, Attendance,
    Leave, PerformanceReview, TrainingProgram, EmployeeTraining,
    EngagementSurvey, PromotionHistory, AuditLog, AnomalyRecord
)
from app.config import settings
import bcrypt

def get_password_hash(password: str) -> str:
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode('utf-8')

# Lists of common names to generate realistic employees
FIRST_NAMES = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda", 
               "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
               "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
               "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
              "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas",
              "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson", "White", "Harris"]

def clean_and_prepare_dataframe(file_path: str):
    print("Loading excel from:", file_path)
    df = pd.read_excel(file_path, sheet_name="Employee_Master")
    
    audit_comments = []
    
    # 0. Handle duplicates
    dup_count = df.duplicated(subset=["Employee_ID"]).sum()
    if dup_count > 0:
        df = df.drop_duplicates(subset=["Employee_ID"])
        audit_comments.append(f"Removed {dup_count} duplicate employee records based on Employee_ID")
    
    # 1. Handle missing values
    # Age
    missing_age = df["Age"].isnull().sum()
    if missing_age > 0:
        median_age = df["Age"].median()
        df["Age"] = df["Age"].fillna(median_age)
        audit_comments.append(f"Filled {missing_age} missing Age records with median {median_age}")
        
    # Salary
    missing_salary = df["Salary"].isnull().sum()
    if missing_salary > 0:
        median_salary = df["Salary"].median()
        df["Salary"] = df["Salary"].fillna(median_salary)
        audit_comments.append(f"Filled {missing_salary} missing Salary records with median {median_salary}")
        
    # Engagement_Score
    missing_eng = df["Engagement_Score"].isnull().sum()
    if missing_eng > 0:
        mean_eng = df["Engagement_Score"].mean()
        df["Engagement_Score"] = df["Engagement_Score"].fillna(mean_eng)
        audit_comments.append(f"Filled {missing_eng} missing Engagement_Score records with mean {mean_eng:.2f}")

    # Job_Satisfaction
    missing_sat = df["Job_Satisfaction"].isnull().sum()
    if missing_sat > 0:
        mode_sat = df["Job_Satisfaction"].mode()[0]
        df["Job_Satisfaction"] = df["Job_Satisfaction"].fillna(mode_sat)
        audit_comments.append(f"Filled {missing_sat} missing Job_Satisfaction records with mode {mode_sat}")
        
    # 2. Outliers (Fix or flag - here we clip logical boundaries and will flag anomalies later)
    # Clip Age to [18, 75]
    outlier_age = ((df["Age"] < 18) | (df["Age"] > 75)).sum()
    if outlier_age > 0:
        df["Age"] = df["Age"].clip(18, 75)
        audit_comments.append(f"Clipped {outlier_age} out-of-bounds Age records to [18, 75]")
        
    # Clip Engagement to [0, 100]
    outlier_eng = ((df["Engagement_Score"] < 0) | (df["Engagement_Score"] > 100)).sum()
    if outlier_eng > 0:
        df["Engagement_Score"] = df["Engagement_Score"].clip(0, 100)
        audit_comments.append(f"Clipped {outlier_eng} out-of-bounds Engagement_Score records to [0, 100]")

    # 3. Clean/Standardize types
    df["Department"] = df["Department"].astype(str).str.strip().str.title()
    df["Job_Role"] = df["Job_Role"].astype(str).str.strip().str.title()
    df["Gender"] = df["Gender"].astype(str).str.strip().str.capitalize()
    df["Overtime"] = df["Overtime"].astype(str).str.strip().str.capitalize()
    df["Attrition"] = df["Attrition"].astype(str).str.strip().str.capitalize()
    
    # 4. Handle Hire Date parsing
    df["Hire_Date"] = pd.to_datetime(df["Hire_Date"]).dt.date
    
    return df, audit_comments

def run_etl(db: Session, file_path: str):
    print("Running ETL pipeline...")
    
    # Clean tables without dropping schema (prevents exclusive lock blocks)
    db.query(Attendance).delete()
    db.query(Leave).delete()
    db.query(PerformanceReview).delete()
    db.query(EmployeeTraining).delete()
    db.query(EngagementSurvey).delete()
    db.query(PromotionHistory).delete()
    db.query(AnomalyRecord).delete()
    db.query(AuditLog).delete()
    db.commit()
    
    # Nullify self-referential manager_ids before deleting employees
    db.query(Employee).update({Employee.manager_id: None})
    db.commit()
    
    db.query(Employee).delete()
    db.query(Designation).delete()
    db.query(Department).delete()
    db.query(TrainingProgram).delete()
    db.commit()
    
    # Ensure default auth users exist (keeps active logins valid)
    print("Ensuring default users exist...")
    for u in [
        {"email": "admin@company.com", "hash": get_password_hash("admin123"), "name": "Super Admin User", "role": "Super Admin"},
        {"email": "hr@company.com", "hash": get_password_hash("hr123"), "name": "HR Manager User", "role": "HR Manager"},
        {"email": "analyst@company.com", "hash": get_password_hash("analyst123"), "name": "HR Analyst User", "role": "HR Analyst"},
        {"email": "recruiter@company.com", "hash": get_password_hash("recruiter123"), "name": "Recruiter User", "role": "Recruiter"},
        {"email": "viewer@company.com", "hash": get_password_hash("viewer123"), "name": "Guest Viewer User", "role": "Viewer"},
    ]:
        existing = db.query(User).filter(User.email == u["email"]).first()
        if not existing:
            db.add(User(email=u["email"], password_hash=u["hash"], full_name=u["name"], role=u["role"]))
    db.commit()

    # Load and clean the new dataset
    df, audit_comments = clean_and_prepare_dataframe(file_path)
    
    # 2. Extract Departments and Designations
    print("Extracting departments and designations...")
    unique_depts = df["Department"].unique()
    dept_map = {}
    for d_name in unique_depts:
        dept = Department(name=d_name, description=f"{d_name} Department")
        db.add(dept)
        db.commit()
        dept_map[d_name] = dept.id
        
    unique_roles = df[["Department", "Job_Role"]].drop_duplicates()
    desg_map = {} # (dept_name, role_name) -> designation_id
    for _, row in unique_roles.iterrows():
        dept_name = row["Department"]
        role_name = row["Job_Role"]
        dept_id = dept_map[dept_name]
        
        desg = Designation(title=role_name, department_id=dept_id)
        db.add(desg)
        db.commit()
        desg_map[(dept_name, role_name)] = desg.id
        
    # 3. Create Training Programs
    print("Creating training programs...")
    courses = [
        TrainingProgram(title="Onboarding & Corporate Culture", description="Introduction to organization core values", duration_hours=8.0),
        TrainingProgram(title="Information Security & Compliance", description="Data security and compliance training", duration_hours=4.0),
        TrainingProgram(title="Intermediate Leadership Skills", description="Developing leadership potential", duration_hours=16.0),
        TrainingProgram(title="Advanced Project Management", description="Agile frameworks and scrum", duration_hours=24.0),
        TrainingProgram(title="Data-Driven Decision Making", description="Using stats in workplace decision making", duration_hours=12.0)
    ]
    db.add_all(courses)
    db.commit()
    
    # Load programs map
    programs = db.query(TrainingProgram).all()
    
    # 4. Seeding Employees & Historical Data
    print(f"Seeding {len(df)} employees. This may take a minute...")
    
    # Generate static employee data to speed up insert
    db_employees = []
    
    # For bulk inserts, we'll write in chunks of 500
    chunk_size = 500
    total_records = len(df)
    
    # Let's track employee models for relationships
    # We will generate daily attendance, leave, performance reviews, training history, surveys, salary bumps.
    # To keep database size manageable but realistic:
    # - Surveys: 1 survey record per employee (using Excel's Engagement_Score and Job_Satisfaction).
    # - Attendance: Generate past 30 days of attendance for a subset of 300 employees (to keep execution fast) and past 7 days for the rest.
    # - Leaves: Generate 1-3 leave records per employee.
    # - Performance: 1 performance review record per employee.
    # - Trainings: Enroll each employee in 1-2 programs.
    # - Salaries: Add 1-2 history points.
    
    created_employees_list = []
    
    # Cache mapping variables
    dept_ids_list = list(dept_map.values())
    
    # Let's seed employee records
    print("Inserting employee table records...")
    for idx, row in df.iterrows():
        emp_code = str(row["Employee_ID"])
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = f"{first_name.lower()}.{last_name.lower()}.{emp_code.lower()}@company.com"
        
        dept_name = row["Department"]
        role_name = row["Job_Role"]
        
        dept_id = dept_map.get(dept_name)
        desg_id = desg_map.get((dept_name, role_name))
        
        hire_date = row["Hire_Date"]
        age = float(row["Age"])
        salary = float(row["Salary"])
        gender = row["Gender"]
        overtime = row["Overtime"]
        attrition = row["Attrition"]
        status = "Inactive" if attrition == "Yes" else "Active"
        
        emp = Employee(
            employee_code=emp_code,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=f"+1-{random.randint(100,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}",
            gender=gender,
            age=age,
            hire_date=hire_date,
            department_id=dept_id,
            designation_id=desg_id,
            salary=salary,
            status=status,
            overtime=overtime,
            attrition=attrition
        )
        db.add(emp)
        
        # Flush periodically to get IDs
        if (idx + 1) % chunk_size == 0 or (idx + 1) == total_records:
            db.commit()
            print(f"Seeded {idx + 1}/{total_records} employees...")
            
    # Load all employees with IDs
    employees = db.query(Employee).all()
    emp_ids = [e.id for e in employees]
    
    # Assign managers (set manager_id to a random manager/director in the same department or general manager)
    print("Assigning manager IDs...")
    dept_directors = {} # dept_id -> list of manager employees
    for emp in employees:
        desg = db.query(Designation).filter(Designation.id == emp.designation_id).first()
        if desg and ("Manager" in desg.title or "Director" in desg.title or "Lead" in desg.title):
            dept_directors.setdefault(emp.department_id, []).append(emp.id)
            
    # Update manager_id
    for emp in employees:
        directors = dept_directors.get(emp.department_id, [])
        # Filter out self
        directors = [d for d in directors if d != emp.id]
        if directors:
            emp.manager_id = random.choice(directors)
        elif emp_ids:
            # Fallback to random employee
            fallback_managers = [e for e in emp_ids if e != emp.id]
            if fallback_managers:
                emp.manager_id = fallback_managers[0]
                
    db.commit()
    print("Manager assignment complete.")
    
    # 5. Seed surveys, performance reviews, trainings, attendance, leaves
    print("Generating survey and review records...")
    
    surveys_to_add = []
    reviews_to_add = []
    trainings_to_add = []
    leaves_to_add = []
    
    # We will generate a historical path for each employee
    today = datetime.now().date()
    
    for emp, row in zip(employees, df.itertuples()):
        # Engagement survey from Excel row
        survey_date = today - timedelta(days=random.randint(15, 120))
        survey = EngagementSurvey(
            employee_id=emp.id,
            survey_date=survey_date,
            engagement_score=float(row.Engagement_Score),
            job_satisfaction=float(row.Job_Satisfaction),
            work_life_balance=float(random.choice([1.0, 2.0, 3.0, 4.0, 5.0]))
        )
        surveys_to_add.append(survey)
        
        # Performance review
        # Match rating somewhat with Job_Satisfaction
        sat = float(row.Job_Satisfaction)
        if sat >= 4.0:
            rating = random.choice([4, 5])
        elif sat <= 2.0:
            rating = random.choice([1, 2, 3])
        else:
            rating = random.choice([3, 4])
            
        review = PerformanceReview(
            employee_id=emp.id,
            review_date=today - timedelta(days=random.randint(30, 180)),
            performance_rating=rating,
            feedback=f"Employee shows {'strong' if rating >= 4 else 'adequate' if rating == 3 else 'needs improvement'} performance in the current role.",
            reviewer_id=emp.manager_id
        )
        reviews_to_add.append(review)
        
        # Training Programs
        num_trainings = random.randint(1, 2)
        selected_courses = random.sample(programs, num_trainings)
        for course in selected_courses:
            prog_status = random.choice(["Completed", "Completed", "Completed", "In Progress"])
            score = random.randint(70, 100) if prog_status == "Completed" else None
            comp_date = today - timedelta(days=random.randint(10, 90)) if prog_status == "Completed" else None
            
            emp_prog = EmployeeTraining(
                employee_id=emp.id,
                training_id=course.id,
                status=prog_status,
                score=score,
                completion_date=comp_date
            )
            trainings_to_add.append(emp_prog)
            
        # Leaves
        if random.random() < 0.6: # 60% of employees have taken leave
            num_leaves = random.randint(1, 3)
            for _ in range(num_leaves):
                leave_days = random.randint(1, 10)
                start_l = today - timedelta(days=random.randint(30, 250))
                end_l = start_l + timedelta(days=leave_days)
                
                leave_type = random.choice(["Sick", "Casual", "Annual"])
                leave_status = random.choice(["Approved", "Approved", "Approved", "Rejected"])
                
                leave_rec = Leave(
                    employee_id=emp.id,
                    leave_type=leave_type,
                    start_date=start_l,
                    end_date=end_l,
                    reason=f"Requesting {leave_type} leave for personal reasons.",
                    status=leave_status
                )
                leaves_to_add.append(leave_rec)
                
    # Bulk insert surveys, performance, trainings, leaves in chunks
    print("Seeding surveys, reviews, trainings and leaves...")
    db.add_all(surveys_to_add)
    db.add_all(reviews_to_add)
    db.add_all(trainings_to_add)
    db.add_all(leaves_to_add)
    db.commit()
    
    # 6. Seed Attendance (Generate daily attendance for last 10 days for ALL employees to show active status)
    print("Generating attendance records (last 10 days)...")
    attendance_to_add = []
    for day_offset in range(10):
        att_date = today - timedelta(days=day_offset)
        # Skip Sunday
        if att_date.weekday() == 6:
            continue
            
        for emp in employees:
            # If employee status is inactive, only write attendance if date is before their "attrition date"
            # Since we don't have explicit attrition date, let's assume attrited employees left in the last 15-45 days,
            # so they won't have attendance for the last 10 days.
            if emp.status == "Inactive":
                continue
                
            # Randomize status
            rand_val = random.random()
            if rand_val < 0.92:
                att_status = "Present"
                check_in = "09:00"
                check_out = "18:00"
                duration = 9.0
            elif rand_val < 0.96:
                att_status = "Late"
                check_in = f"09:{random.randint(15,45)}"
                check_out = "18:00"
                duration = 8.5
            else:
                att_status = "Absent"
                check_in = None
                check_out = None
                duration = 0.0
                
            att_rec = Attendance(
                employee_id=emp.id,
                date=att_date,
                status=att_status,
                check_in=check_in,
                check_out=check_out,
                duration_hours=duration
            )
            attendance_to_add.append(att_rec)
            
            # Flush if list is huge
            if len(attendance_to_add) >= 5000:
                db.add_all(attendance_to_add)
                db.commit()
                attendance_to_add = []
                
    if attendance_to_add:
        db.add_all(attendance_to_add)
        db.commit()
        
    print("Attendance seeding complete.")
    
    # 7. Write Audit logs & Anomalies
    print("Creating audit logs and running initial anomaly detection...")
    log = AuditLog(
        table_name="employees",
        action="ETL",
        record_id=f"1-{total_records}",
        changed_by="ETL Pipeline",
        old_value="Raw Excel Sheet",
        new_value=f"Imported {total_records} rows into database. Cleaned: " + "; ".join(audit_comments)
    )
    db.add(log)
    db.commit()
    
    # Run initial anomaly detection
    detect_anomalies_and_seed(db)
    
    print("ETL and seeding successfully completed!")

def detect_anomalies_and_seed(db: Session):
    print("Running initial outlier anomaly detection...")
    employees = db.query(Employee).all()
    if not employees:
        return
        
    salaries = [e.salary for e in employees if e.salary is not None]
    ages = [e.age for e in employees if e.age is not None]
    
    if len(salaries) < 10:
        return
        
    # Statistical thresholds for Salary
    q1_sal, q3_sal = np.percentile(salaries, [25, 75])
    iqr_sal = q3_sal - q1_sal
    lower_sal_limit = q1_sal - 1.5 * iqr_sal
    upper_sal_limit = q3_sal + 1.5 * iqr_sal
    
    mean_sal = np.mean(salaries)
    std_sal = np.std(salaries)
    
    anomalies_to_add = []
    
    for emp in employees:
        # Check Salary outliers via IQR
        if emp.salary is not None:
            if emp.salary < lower_sal_limit or emp.salary > upper_sal_limit:
                desc = f"Salary outlier detected by IQR. Employee salary of ${emp.salary:,.2f} is outside the typical range [${lower_sal_limit:,.2f}, ${upper_sal_limit:,.2f}]."
                score = abs((emp.salary - mean_sal) / std_sal) if std_sal > 0 else 1.0
                anomalies_to_add.append(AnomalyRecord(
                    employee_id=emp.id,
                    metric_name="Salary",
                    value=emp.salary,
                    method_used="IQR",
                    score=float(score),
                    description=desc,
                    status="Unresolved"
                ))
                
            # Check Salary outliers via Z-score (> 2.5 std devs)
            elif std_sal > 0 and abs((emp.salary - mean_sal) / std_sal) > 2.5:
                score = abs((emp.salary - mean_sal) / std_sal)
                desc = f"Salary anomaly detected by Z-score ({score:.2f} standard deviations from mean). Salary is ${emp.salary:,.2f} (mean: ${mean_sal:,.2f})."
                anomalies_to_add.append(AnomalyRecord(
                    employee_id=emp.id,
                    metric_name="Salary",
                    value=emp.salary,
                    method_used="Z-Score",
                    score=float(score),
                    description=desc,
                    status="Unresolved"
                ))
                
        # Business rule check: Overtime is Yes but Engagement Score is very low (< 35)
        # Find surveys for employee
        survey = db.query(EngagementSurvey).filter(EngagementSurvey.employee_id == emp.id).first()
        if survey and emp.overtime == "Yes" and survey.engagement_score < 40:
            desc = f"Overtime Burnout Risk: Employee works overtime but reports low engagement score ({survey.engagement_score:.1f}/100) and low job satisfaction ({survey.job_satisfaction:.1f}/5.0)."
            anomalies_to_add.append(AnomalyRecord(
                employee_id=emp.id,
                metric_name="Engagement_Overtime",
                value=survey.engagement_score,
                method_used="Business Rule",
                score=1.0,
                description=desc,
                status="Unresolved"
            ))
            
    # Add anomalies
    if anomalies_to_add:
        # Cap anomalies to first 100 to prevent overwhelming
        db.add_all(anomalies_to_add[:100])
        db.commit()
        print(f"Detected and logged {len(anomalies_to_add[:100])} initial anomalies.")
        
if __name__ == "__main__":
    db = SessionLocal()
    file_path = r"C:\Users\venkatesh\Downloads\Master_HumanResources&_Recruitment_Data.xlsx"
    try:
        run_etl(db, file_path)
    finally:
        db.close()
