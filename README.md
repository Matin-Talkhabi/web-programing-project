# 💸 Expense Tracker 2.0

<div align="center">

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React_18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)

**A modern, full-stack expense tracking platform featuring AI-powered Receipt OCR, Natural Language Financial Analytics, interactive dashboards, and complete CRUD management.**

[Features](#-features) • [Quick Start](#-quick-start) • [Mock Data](#-seed--mock-data) • [API Documentation](#-api-endpoints) • [Tech Stack](#-tech-stack)

</div>

---

## 🌟 Features

### 📋 Full Expense CRUD & Approval Flow
- **Create, Read, Update, Delete:** Add expenses with customizable descriptions, amounts, and categories (`meals`, `transportation`, `office`, `travel`, `entertainment`, `other`).
- **Approval Workflow:** Easily transition expenses across lifecycle statuses: `PENDING`, `PAID`, `REIMBURSED`, and `REJECTED`.
- **Search & Filters:** Real-time multi-criteria filtering by category, status, and search query with dynamic sorting (by date, amount, description).

### 📷 Smart Receipt OCR (Tesseract + Standalone Fallback)
- **Image Scanning:** Upload receipt or invoice images to automatically extract merchant name, transaction date, line items, and total amount.
- **Resilient Architecture:** Runs asynchronously with **Celery + Redis** in production, with an **automatic fallback** to FastAPI background tasks if Redis is not running.
- **Receipt & OCR Modal:** Inspect receipt thumbnails, raw extracted OCR text, and itemized breakdowns directly from each expense card.

### 🤖 AI Financial Assistant & Natural Language Q&A
- **Natural Language Inquiries:** Ask questions about your spending like:
  - *"How much did I spend in total?"*
  - *"How much did I spend on meals this month?"*
  - *"Show me all pending expenses."*
  - *"What is my highest spending category?"*
- **RAG & Hybrid Engine:** Connects to local LLMs (via `gpt4all`) with a rule-based fallback system that analyzes aggregate spending metrics.

### 📊 Interactive Visual Analytics
- **Summary KPI Cards:** Total spend, average transaction amount, transaction volume, and pending approval count.
- **Visual Breakdowns:** Interactive **Donut/Pie Charts** by category and status using **Recharts**.
- **Trend Analysis:** 7-day spending trends to track day-to-day cash flow.

### 📥 One-Click CSV Data Export
- Download comprehensive expense history in standard CSV format (`GET /expenses-export/csv`) with one click for accounting or external spreadsheet analysis.

### ⚡ One-Click Automated Launcher (Windows)
- Automated `.bat` scripts (`start.bat` and `stop.bat`) that set up the environment, install dependencies, launch backend and frontend servers in separate windows, and launch your browser.

---

## 🚀 Quick Start

### Option 1: ⚡ One-Click Start (Recommended for Windows)

Simply double-click the **`start.bat`** file in the root directory:
```bat
start.bat
```
This script automatically:
1. Verifies Python 3.9+ and Node.js 16+ installation.
2. Creates the Python virtual environment (`backend/venv`) and installs backend dependencies.
3. Installs frontend `npm` packages (if not already installed).
4. Launches the **FastAPI Backend** on port `8000`.
5. Launches the **React Frontend** on port `3000`.
6. Opens `http://localhost:3000` in your default browser.

To stop both services cleanly at any time:
```bat
stop.bat
```

---

### Option 2: 🛠️ Manual Setup

#### 1. Backend Setup
```bash
cd backend

# Create and activate virtual environment
python -m venv venv

# On Windows:
.\venv\Scripts\activate
# On Linux / macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server on port 8000
python -m uvicorn app.main:app --reload --port 8000
```

*(Optional) Start Celery worker if Redis is running:*
```bash
celery -A app.tasks worker --loglevel=info
```

#### 2. Frontend Setup
```bash
cd frontend

# Install packages
npm install

# Start React development server on port 3000
npm start
```

---

### Option 3: 🐳 Docker Compose

Run the entire stack with Docker Compose:
```bash
docker-compose up --build
```

---

## 🔑 Default Credentials

- **Username:** `admin`
- **Password:** `admin`

---

## 🎲 Seed & Mock Data

To populate your database with **500 realistic, itemized transactions** spread across the past 90 days with varied categories, approval statuses, and OCR data:

```bash
# With backend venv activated:
python backend/seed_data.py 500
```

---

## 🛠️ Tech Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Frontend** | React 18, Tailwind CSS | Responsive UI with modular components |
| **Data Viz** | Recharts, Lucide Icons | Interactive charts, clean badges, and icons |
| **Backend** | FastAPI, Python 3.10+ | High-performance asynchronous REST API |
| **Database** | SQLAlchemy, SQLite / Postgres | Cross-platform ORM with universal UUIDs |
| **Task Queue** | Celery + Redis | Async background processing with standalone fallback |
| **OCR Engine** | Tesseract (pytesseract) + PIL | Image parsing and receipt text extraction |
| **AI / NLP** | GPT4All + Rule-Based RAG | Natural language financial queries |
| **DevOps** | Docker, Docker Compose, Batch | Containerization and one-click automation scripts |

---

## 📡 API Endpoints

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :---: |
| `POST` | `/token` | Authenticate user and receive access token | ❌ |
| `GET` | `/expenses/` | List expenses (supports `category`, `status`, `search`, `limit`) | ❌ |
| `POST` | `/expenses/` | Create a new expense record | ✅ |
| `GET` | `/expenses/{id}` | Retrieve details of a specific expense | ❌ |
| `PUT` | `/expenses/{id}` | Update description, amount, or category | ✅ |
| `PATCH` | `/expenses/{id}/status` | Update approval status (`PENDING`, `PAID`, etc.) | ✅ |
| `DELETE` | `/expenses/{id}` | Permanently delete an expense | ✅ |
| `GET` | `/expenses-export/csv` | Download all expenses in CSV format | ❌ |
| `POST` | `/upload-receipt/` | Upload receipt image for OCR processing | ❌ |
| `GET` | `/receipt-result/{task_id}` | Check OCR task status and retrieve extracted data | ❌ |
| `POST` | `/chat/` | Query expenses using natural language questions | ✅ |
| `POST` | `/summaries/` | Generate aggregate spending summaries | ✅ |

---

## 📁 Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI routes (CRUD, Upload, Export, Chat)
│   │   ├── tasks.py        # OCR & LLM processing (Celery & Standalone fallback)
│   │   ├── models.py       # SQLAlchemy models (SQLite/PostgreSQL compatible)
│   │   ├── schemas.py      # Pydantic validation schemas
│   │   ├── crud.py         # Database query & mutation operations
│   │   ├── database.py     # Database engine, connection & directory initialization
│   │   ├── auth.py         # JWT and credential validation
│   │   └── uploads/        # Stored receipt images (served as static files)
│   ├── data/               # SQLite database storage (expenses.db)
│   ├── seed_data.py        # Generator for 500+ realistic mock transactions
│   ├── test_llm.py         # Test utility for local LLM loading
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Container specification with Tesseract OCR
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── analytics/  # Donut & bar charts dashboard (Analytics.js)
│   │   │   ├── auth/       # Login form component (LoginForm.js)
│   │   │   ├── chat/       # Natural language AI chat interface (ChatInterface.js)
│   │   │   ├── expenses/   # Form, OCR upload, and expense list (ExpenseList.js)
│   │   │   └── ui/         # Reusable UI primitives (Button, Card, Badge, Modal)
│   │   ├── hooks/          # Custom hooks (useAuth, useExpenses)
│   │   ├── utils/          # API client (api.js) and calculation helpers
│   │   └── App.jsx         # Application root layout & tab routing
│   ├── package.json        # Frontend dependencies and scripts
│   └── tailwind.config.js  # Tailwind CSS configuration
├── start.bat               # One-click launcher for Windows
├── stop.bat                # One-click service stopper for Windows
├── docker-compose.yml      # Multi-container orchestration
└── README.md               # Project documentation
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).


