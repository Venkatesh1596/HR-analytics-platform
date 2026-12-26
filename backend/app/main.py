from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import router
from app.database import engine, Base, SessionLocal
from app.etl import run_etl
from app.models import Employee
import os

app = FastAPI(title="HR Analytics & Turnover Prediction Platform", version="1.0.0")

# Enable CORS for frontend web client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend origin (e.g. http://localhost:5173)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")

@app.on_event("startup")
def startup_event():
    print("Starting up HR Analytics application...")
    # Initialize DB tables
    Base.metadata.create_all(bind=engine)
    
    # Auto-seed only if database is empty
    db = SessionLocal()
    try:
        if db.query(Employee).count() == 0:
            excel_path = r"C:\Users\venkatesh\Downloads\Master_HumanResources&_Recruitment_Data.xlsx"
            if os.path.exists(excel_path):
                run_etl(db, excel_path)
            else:
                print(f"Warning: Master HR excel dataset not found at {excel_path}. Skipping ETL auto-seed.")
        else:
            print("Database already populated. Skipping startup ETL auto-seed.")
    except Exception as e:
        print("ETL Seeding failed during startup:", e)
    finally:
        db.close()

@app.get("/")
def root():
    return {
        "status": "online",
        "message": "Welcome to the HR Analytics & Turnover Prediction Platform API.",
        "documentation": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
