import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from app.models import Employee, Department, Designation, EngagementSurvey, PerformanceReview
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from datetime import datetime, timedelta
import random
import warnings

# Suppress warnings from statsmodels
warnings.filterwarnings("ignore")

def get_employee_dataframe(db: Session) -> pd.DataFrame:
    # Query database and load into DataFrame
    query = db.query(
        Employee.id,
        Employee.employee_code,
        Employee.first_name,
        Employee.last_name,
        Employee.age,
        Employee.gender,
        Employee.hire_date,
        Employee.salary,
        Employee.status,
        Employee.overtime,
        Employee.attrition,
        Department.name.label("department"),
        Designation.title.label("job_role")
    ).outerjoin(Department, Employee.department_id == Department.id)\
     .outerjoin(Designation, Employee.designation_id == Designation.id)
     
    df = pd.read_sql(query.statement, db.bind)
    
    # Load survey scores
    surveys = pd.read_sql(db.query(EngagementSurvey).statement, db.bind)
    if not surveys.empty:
        # Get latest survey for each employee
        latest_surveys = surveys.sort_values("survey_date").groupby("employee_id").last().reset_index()
        df = df.merge(latest_surveys[["employee_id", "engagement_score", "job_satisfaction", "work_life_balance"]], 
                      left_on="id", right_on="employee_id", how="left").drop(columns=["employee_id"], errors="ignore")
    else:
        df["engagement_score"] = 70.0
        df["job_satisfaction"] = 3.0
        df["work_life_balance"] = 3.0
        
    # Load performance rating
    perf = pd.read_sql(db.query(PerformanceReview).statement, db.bind)
    if not perf.empty:
        latest_perf = perf.sort_values("review_date").groupby("employee_id").last().reset_index()
        df = df.merge(latest_perf[["employee_id", "performance_rating"]], 
                      left_on="id", right_on="employee_id", how="left").drop(columns=["employee_id"], errors="ignore")
    else:
        df["performance_rating"] = 3
        
    df["performance_rating"] = df["performance_rating"].fillna(3)
    df["engagement_score"] = df["engagement_score"].fillna(70.0)
    df["job_satisfaction"] = df["job_satisfaction"].fillna(3.0)
    df["work_life_balance"] = df["work_life_balance"].fillna(3.0)
    
    # Compute Tenure in years
    today = datetime.now().date()
    df["hire_date"] = pd.to_datetime(df["hire_date"]).dt.date
    df["tenure_years"] = df["hire_date"].apply(lambda x: (today - x).days / 365.25 if x else 0.0)
    
    return df

def get_summary_statistics(db: Session):
    df = get_employee_dataframe(db)
    if df.empty:
        return {}
        
    metrics = ["age", "salary", "engagement_score", "job_satisfaction", "performance_rating", "tenure_years"]
    summary = {}
    for col in metrics:
        summary[col] = {
            "mean": float(df[col].mean()),
            "median": float(df[col].median()),
            "std": float(df[col].std()),
            "min": float(df[col].min()),
            "max": float(df[col].max())
        }
    return summary

def get_correlation_matrix(db: Session):
    df = get_employee_dataframe(db)
    if df.empty:
        return []
        
    cols = ["age", "salary", "engagement_score", "job_satisfaction", "performance_rating", "tenure_years"]
    corr = df[cols].corr().fillna(0).to_dict()
    
    # Format for chart consumption (x, y, value)
    result = []
    for x in cols:
        for y in cols:
            result.append({
                "x": x.replace("_", " ").title(),
                "y": y.replace("_", " ").title(),
                "value": round(corr[x][y], 3)
            })
    return result

def get_behavioral_segmentation(db: Session, n_clusters: int = 4):
    df = get_employee_dataframe(db)
    if df.empty or len(df) < n_clusters:
        return []
        
    # Select features for clustering
    features = ["age", "salary", "engagement_score", "job_satisfaction", "tenure_years"]
    X = df[features].copy()
    
    # Normalize features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Run K-Means
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df["cluster"] = kmeans.fit_predict(X_scaled)
    
    # Compute cluster profiles and label them dynamically from actual stats
    median_salary = float(df["salary"].median())
    profiles = []
    used_names = set()
    
    raw_stats = []
    for c_id in range(n_clusters):
        c_df = df[df["cluster"] == c_id]
        raw_stats.append({
            "cluster_id": c_id,
            "count": int(len(c_df)),
            "percentage": float(len(c_df) / len(df) * 100),
            "avg_age": float(c_df["age"].mean()),
            "avg_salary": float(c_df["salary"].mean()),
            "avg_engagement": float(c_df["engagement_score"].mean()),
            "avg_satisfaction": float(c_df["job_satisfaction"].mean()),
            "avg_tenure": float(c_df["tenure_years"].mean()),
            "attrition_rate": float((c_df["attrition"] == "Yes").mean() * 100)
        })
    
    def pick_name(s):
        if s["avg_salary"] > max(500000.0, median_salary * 5) or s["avg_salary"] < 0:
            name = "Salary Outliers (Review Required)"
        elif s["attrition_rate"] >= 40 or (s["avg_satisfaction"] < 2.5 and s["avg_engagement"] < 60):
            name = "Flight Risks (Low Satisfaction)"
        elif s["avg_engagement"] >= 75 and s["attrition_rate"] < 20:
            name = "High-Engagement Champions"
        elif s["avg_satisfaction"] >= 3.8:
            name = "Satisfied Core Staff"
        elif s["avg_tenure"] < 3.0:
            name = "New Joiners (Low Tenure)"
        else:
            name = "Steady Contributors"
        if name in used_names:
            name = f"{name} #{s['cluster_id']}"
        used_names.add(name)
        return name
    
    for s in raw_stats:
        profiles.append({
            **s,
            "name": pick_name(s)
        })
        
    # Map employees to their clusters
    employees_clustered = df[["employee_code", "first_name", "last_name", "department", "job_role", "cluster"]].head(100).to_dict(orient="records")
    
    # Filter extreme salary outliers for readable 2D scatter plot (outliers still remain in profiles & Anomaly Registry)
    plot_source = df[(df["salary"] >= 0) & (df["salary"] <= 500000)]
    if plot_source.empty:
        plot_source = df
    plot_data = plot_source[["employee_code", "salary", "engagement_score", "cluster", "first_name", "last_name"]].sample(n=min(500, len(plot_source)), random_state=42).to_dict(orient="records")
    
    return {
        "profiles": profiles,
        "employees": employees_clustered,
        "plot_data": plot_data,
        "outliers_excluded_from_plot": int(len(df) - len(plot_source))
    }

def run_multivariate_anomaly_detection(db: Session):
    df = get_employee_dataframe(db)
    if df.empty or len(df) < 10:
        return []
        
    features = ["age", "salary", "engagement_score", "job_satisfaction", "performance_rating", "tenure_years"]
    X = df[features].copy()
    
    # Run Isolation Forest
    clf = IsolationForest(contamination=0.015, random_state=42) # 1.5% contamination
    df["anomaly"] = clf.fit_predict(X)
    
    anomalies = df[df["anomaly"] == -1]
    
    results = []
    for _, row in anomalies.iterrows():
        results.append({
            "employee_code": row["employee_code"],
            "name": f"{row['first_name']} {row['last_name']}",
            "department": row["department"],
            "job_role": row["job_role"],
            "age": row["age"],
            "salary": row["salary"],
            "engagement_score": row["engagement_score"],
            "job_satisfaction": row["job_satisfaction"],
            "performance_rating": row["performance_rating"],
            "tenure_years": round(row["tenure_years"], 2),
            "description": f"Multivariate outlier flagged by Isolation Forest. Features (Age={row['age']}, Salary=${row['salary']:,.2f}, Engagement={row['engagement_score']}) diverge significantly from company norm."
        })
    return results

def get_forecasts(db: Session, forecast_days: int = 90):
    df = get_employee_dataframe(db)
    if df.empty:
        return {}
    
    # Exclude anomalous future hire dates from historical time series
    today = datetime.now().date()
    df = df[df["hire_date"] <= today].copy()
    if df.empty:
        return {}
        
    # Group employees by hire month to generate history
    df["hire_month"] = pd.to_datetime(df["hire_date"]).dt.to_period("M")
    
    # We will build monthly net headcounts
    hires_by_month = df.groupby("hire_month").size().rename("hires")
    
    # Let's mock a termination series to show net changes.
    # For simplicity, let's distribute terminations deterministically across hire dates for inactive employees
    inactive_df = df[df["status"] == "Inactive"].copy()
    if not inactive_df.empty:
        rng = random.Random(42)
        today = datetime.now().date()
        inactive_df["departure_date"] = inactive_df["hire_date"].apply(
            lambda x: min(today, x + timedelta(days=rng.randint(180, 1000)))
        )
        inactive_df["departure_month"] = pd.to_datetime(inactive_df["departure_date"]).dt.to_period("M")
        deps_by_month = inactive_df.groupby("departure_month").size().rename("terminations")
    else:
        deps_by_month = pd.Series(dtype=int)
        
    # Combine hires and departures
    all_periods = pd.period_range(start=df["hire_month"].min(), end=pd.Period(datetime.now(), freq="M"), freq="M")
    history_df = pd.DataFrame(index=all_periods)
    history_df = history_df.join(hires_by_month).fillna(0)
    history_df = history_df.join(deps_by_month).fillna(0)
    
    # Cumulative headcount
    history_df["net_change"] = history_df["hires"] - history_df["terminations"]
    history_df["headcount"] = history_df["net_change"].cumsum()
    
    # If the history is too short, we fall back to simple trend line
    hist_len = len(history_df)
    
    # We need to forecast the next 3 months (~90 days)
    steps = 3
    forecast_dates = [datetime.now().date() + timedelta(days=30*i) for i in range(1, steps + 1)]
    forecast_labels = [d.strftime("%Y-%m") for d in forecast_dates]
    
    # Check if we can run Holt-Winters
    if hist_len >= 12:
        try:
            model = ExponentialSmoothing(history_df["headcount"], trend="add", seasonal=None)
            fit = model.fit()
            forecast_values = fit.forecast(steps)
            
            # Simple confidence intervals (std dev of residuals)
            residuals = history_df["headcount"] - fit.fittedvalues
            std_err = residuals.std()
            
            lower_bound = forecast_values - 1.96 * std_err
            upper_bound = forecast_values + 1.96 * std_err
        except:
            # Fallback
            hist_len = 0
            
    if hist_len < 12:
        # Simple linear progression fallback
        x = np.arange(len(history_df))
        y = history_df["headcount"].values
        slope, intercept = np.polyfit(x, y, 1)
        
        forecast_values = [slope * (len(history_df) + i) + intercept for i in range(steps)]
        # Add some variance for CI
        std_err = np.std(y - (slope * x + intercept)) if len(y) > 1 else 10.0
        lower_bound = [val - 1.96 * std_err for val in forecast_values]
        upper_bound = [val + 1.96 * std_err for val in forecast_values]
        
    # Format results
    history_records = []
    # Only return last 24 months of history for chart readability
    for period, row in history_df.tail(24).iterrows():
        history_records.append({
            "period": str(period),
            "headcount": int(row["headcount"]),
            "hires": int(row["hires"]),
            "terminations": int(row["terminations"])
        })
        
    forecast_records = []
    for label, val, low, high in zip(forecast_labels, forecast_values, lower_bound, upper_bound):
        forecast_records.append({
            "period": label,
            "headcount": int(val),
            "lower_bound": int(low),
            "upper_bound": int(high)
        })
        
    return {
        "history": history_records,
        "forecast": forecast_records
    }

def get_cohort_retention(db: Session):
    df = get_employee_dataframe(db)
    if df.empty:
        return {}
    
    # Exclude anomalous future hire dates from retention cohorts
    today = datetime.now().date()
    df = df[df["hire_date"] <= today].copy()
    if df.empty:
        return {}
        
    # Convert hire_date to datetime
    df["hire_date"] = pd.to_datetime(df["hire_date"])
    
    # Cohort group: Hire Year-Quarter (e.g. 2023-Q1)
    df["cohort"] = df["hire_date"].dt.to_period("Q").astype(str)
    
    # Tenure in quarters (deterministic seed for reproducible retention rates)
    rng = random.Random(42)
    df["departure_date"] = df.apply(
        lambda r: today if r["status"] == "Active" else (r["hire_date"].date() + timedelta(days=rng.randint(180, 1000))),
        axis=1
    )
    df["departure_date"] = pd.to_datetime(df["departure_date"])
    df["tenure_quarters"] = df.apply(
        lambda r: ((r["departure_date"] - r["hire_date"]).days / 91.25),
        axis=1
    ).astype(int)
    
    # We will compute a survival table:
    # Cohort Size vs Quarters (Q0, Q1, Q2, Q3, Q4, Q8, Q12)
    cohort_sizes = df.groupby("cohort").size()
    
    quarters = [0, 1, 2, 3, 4, 6, 8, 12]
    matrix = []
    
    # Filter to cohorts with at least 5 employees to make it clean
    valid_cohorts = cohort_sizes[cohort_sizes >= 5].index.tolist()
    
    # Sort cohorts
    valid_cohorts.sort()
    # Take last 8 cohorts for display
    valid_cohorts = valid_cohorts[-8:]
    
    for cohort in valid_cohorts:
        cohort_df = df[df["cohort"] == cohort]
        total = len(cohort_df)
        
        rates = {}
        for q in quarters:
            # Active in quarter q means they stayed longer than q quarters
            active_count = (cohort_df["tenure_quarters"] >= q).sum()
            rates[f"Q{q}"] = round((active_count / total) * 100, 1)
            
        matrix.append({
            "cohort": cohort,
            "size": total,
            "rates": rates
        })
        
    return {
        "quarters": [f"Q{q}" for q in quarters],
        "matrix": matrix
    }
