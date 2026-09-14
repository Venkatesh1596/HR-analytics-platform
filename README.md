# Employee Engagement and Turnover Prediction Analytics Platform

This is a complete, enterprise-grade HR Analytics Web Application designed to ingest employee metrics, store them in a normalized relational PostgreSQL database, perform advanced diagnostics (segmentation, trend forecasting, and cohort survival analysis), and expose a premium SaaS dashboard.

---

## 🛠 Technology Stack

### Backend
* **Python FastAPI**: Modern, high-performance REST APIs.
* **SQLAlchemy**: Relational Object-Relational Mapper (ORM).
* **SciKit-Learn & Statsmodels**: Custom machine learning engines:
  * *Segmentation*: K-Means Clustering on employee behaviors.
  * *Anomaly Detection*: Isolation Forest multivariate outliers.
  * *Forecasting*: 90-day Headcount Forecast via Holt-Winters Exponential Smoothing.
  * *Retention Matrix*: Quarterly cohort survival calculations.
* **psycopg2 & Pandas**: Excel data parsing, cleansing, and PostgreSQL seeding.
* **ReportLab & XlsxWriter**: Executive PDF reports and Excel sheet compilation.

### Frontend
* **React + TypeScript + Vite**: Responsive Single Page App.
* **Tailwind CSS (v4)**: Modern custom glassmorphic aesthetics.
* **Framer Motion**: Smooth component entry animations.
* **Recharts**: Beautiful interactive charts.
* **AG Grid**: Advanced administrative spreadsheet directory with searching/filtering/sorting.

---

## ⚙️ Project Architecture

```
/hr-analytics-platform
│
├── /backend
│   ├── /app
│   │   ├── config.py           # Application configurations (JWT, exports, database URL)
│   │   ├── database.py         # SQLAlchemy engine and session initializer
│   │   ├── models.py           # PostgreSQL relational database models
│   │   ├── etl.py              # Excel reader, data cleaner, and seeding module
│   │   ├── analytics.py        # K-Means, Isolation Forest, and Statsmodels forecaster
│   │   ├── auth.py             # JWT generation and Role-Based Access Control (RBAC)
│   │   ├── schemas.py          # Request/response validation schemas
│   │   ├── routes.py           # REST endpoints, CRUD routes, and report generators
│   │   └── main.py             # FastAPI entrypoint, CORS configuration
│   │
│   ├── /tests
│   │   └── test_platform.py    # Pytest auth, database, CRUD, and API verification suite
│   │
│   ├── requirements.txt        # Backend dependencies
│   └── Dockerfile              # Backend image docker config
│
├── /frontend
│   ├── /src
│   │   ├── /components
│   │   │   └── Layout.tsx      # Sidebar navigation shell and dark/light toggles
│   │   ├── /pages
│   │   │   ├── Login.tsx       # Auth and registration portal
│   │   │   ├── Dashboard.tsx   # Executive KPIs and Recharts widgets
│   │   │   ├── Directory.tsx   # AG Grid employee directory with CRUD modals
│   │   │   └── Analytics.tsx   # EDA, K-Means profiles, anomalies, and retention heatmap
│   │   │
│   │   ├── App.tsx             # Routing and authentication guards
│   │   ├── index.css           # Custom glassmorphic utilities and HSL variables
│   │   └── main.tsx            # React mounting
│   │
│   ├── tsconfig.json           # TS rules
│   ├── postcss.config.js       # PostCSS preprocess configs
│   ├── tailwind.config.js      # Tailwind theme extensions
│   ├── nginx.conf              # SPA router serving config
│   └── Dockerfile              # Compile React static files & serve via Nginx
│
└── docker-compose.yml          # Connect database, backend, and frontend
```

---

## 🚀 Getting Started

### Local Development Setup

#### 1. Start PostgreSQL
Ensure you have a PostgreSQL server running on `localhost:5432` with username `postgres` and password `1234`. 
Create a database named `hr_analytics`:
```sql
CREATE DATABASE hr_analytics;
```

#### 2. Run Backend
1. Navigate to `/backend`
2. Install Python packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python -m app.main
   ```
   *Note: On startup, the backend automatically reads the Excel file from `C:\Users\venkatesh\Downloads\Master_HumanResources&_Recruitment_Data.xlsx`, cleanses duplicate/missing rows, and seeds all relational tables with 5000 employee records.*

#### 3. Run Frontend
1. Navigate to `/frontend`
2. Install Node packages:
   ```bash
   npm install
   ```
3. Run in development mode:
   ```bash
   npm run dev
   ```
4. Open your browser on `http://localhost:5173`.

---

## 🐳 Running with Docker

To run the entire platform (database, backend, and frontend) inside Docker containers:
```bash
docker-compose up --build
```
* The React client will be available on `http://localhost:80`
* The FastAPI backend will be available on `http://localhost:8000`
* The PostgreSQL database will be exposed on port `5433` (to avoid conflicting with any local PostgreSQL instance).
