import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import sys
import os

# Adjust path to find app module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, get_db
from app.main import app
from app.models import User, Employee, Department, Designation
from app.auth import get_password_hash, verify_password

# Use an in-memory SQLite database for fast unit testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Override the database dependency in FastAPI app
app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True, scope="module")
def setup_database():
    # Create tables
    Base.metadata.create_all(bind=engine)
    yield
    # Drop tables
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("./test.db"):
        os.remove("./test.db")

def test_auth_workflows():
    # 1. Test registration
    reg_data = {
        "email": "testadmin@company.com",
        "password": "testpassword123",
        "full_name": "Test Administrator",
        "role": "Super Admin"
    }
    response = client.post("/api/auth/register", json=reg_data)
    assert response.status_code == 201
    assert response.json()["email"] == "testadmin@company.com"
    assert response.json()["role"] == "Super Admin"
    
    # 2. Test login
    login_params = {
        "username": "testadmin@company.com",
        "password": "testpassword123"
    }
    response = client.post(f"/api/auth/login?username={login_params['username']}&password={login_params['password']}")
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert "refresh_token" in token_data
    
    # 3. Test read me profile
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Test Administrator"

def test_department_designation_endpoints():
    db = TestingSessionLocal()
    # Add dummy department/designation to test database
    dept = Department(name="Engineering", description="Software Dev")
    db.add(dept)
    db.commit()
    db.refresh(dept)
    
    desg = Designation(title="Software Engineer", department_id=dept.id)
    db.add(desg)
    db.commit()
    
    # Login to get authorization headers
    login_params = {"username": "testadmin@company.com", "password": "testpassword123"}
    login_res = client.post(f"/api/auth/login?username={login_params['username']}&password={login_params['password']}")
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
    
    # Test GET departments
    response = client.get("/api/departments", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) > 0
    assert response.json()[0]["name"] == "Engineering"

    # Test GET designations
    response = client.get("/api/designations", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) > 0
    assert response.json()[0]["title"] == "Software Engineer"
    db.close()

def test_employee_crud():
    # Login to get headers
    login_params = {"username": "testadmin@company.com", "password": "testpassword123"}
    login_res = client.post(f"/api/auth/login?username={login_params['username']}&password={login_params['password']}")
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
    
    # 1. Create employee
    emp_payload = {
        "employee_code": "EMP_TEST_01",
        "first_name": "John",
        "last_name": "Tester",
        "email": "john.tester@company.com",
        "phone": "+1-555-019-2834",
        "gender": "Male",
        "age": 28.5,
        "hire_date": "2024-01-15",
        "department_id": 1,
        "designation_id": 1,
        "salary": 75000.0,
        "manager_id": None,
        "status": "Active",
        "overtime": "No",
        "attrition": "No"
    }
    response = client.post("/api/employees", json=emp_payload, headers=headers)
    assert response.status_code == 201
    emp_id = response.json()["id"]
    
    # 2. List employees (paginated query)
    response = client.get("/api/employees?page=1&limit=10", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["first_name"] == "John"
    
    # 3. Read single employee details
    response = client.get(f"/api/employees/{emp_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["employee"]["first_name"] == "John"
    
    # 4. Update employee
    update_payload = {"first_name": "Jonathan", "salary": 80000.0}
    response = client.put(f"/api/employees/{emp_id}", json=update_payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["first_name"] == "Jonathan"
    assert response.json()["salary"] == 80000.0
    
    # 5. Delete employee
    response = client.delete(f"/api/employees/{emp_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Employee deleted successfully"
