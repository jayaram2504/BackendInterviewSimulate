# Backend Interview Simulator (PRJ-025)

A GenAI-focused Technical Mock Interview Simulator for Backend, API, DBMS, and System Design engineering roles. The project implements a timed interview workflow, RAG reference document lookup, rubric-based evaluation scoring, a feedback report page, and a history dashboard.

---

## 🚀 Key Features

### 📅 Week 1: Knowledge Base & Basic Flow
- **Interactive Setup**: Choose target domain (API Development, DBMS & SQL, System Design, Python & Backend) and experience level (Junior, Mid-Level, Senior).
- **RAG Ingestion**: Upload PDF, TXT, or MD references to build a local vector index.
- **RAG Fallback Engine**: Seamlessly falls back to custom TF-IDF/BM25 keyword search if running offline or without Gemini API keys, avoiding crash states.

### ⏱️ Week 2: Timed Workflow & Evaluation
- **Visual Countdown Timer**: Monitors answer durations. If a candidate runs out of time, the answer is auto-submitted as a timeout response.
- **Rubric-based Evaluation Matrix**: Scores user responses across four core categories:
  - Technical Accuracy (0-40)
  - Code Quality/Syntax (0-20)
  - Performance Optimization (0-20)
  - Communication/Clarity (0-20)
- **RAG Retrieval Context**: Checks response correctness against reference knowledge bases.

### 📊 Week 3: Dashboard & Access Management
- **History Dashboard**: Uses SQLAlchemy with an SQLite backend to permanently log interview attempts, scores, and timestamps.
- **Expandable Review Panels**: Drill down into past sessions to view questions, your answers, detailed score breakdowns, and coach feedback.
- **Flexible Deployments**: Supports starting EITHER a client-server setup (FastAPI + Streamlit) OR running a unified Streamlit server (standalone mode) which communicates directly with the Python DB interface if the API port is offline.

---

## 📁 Directory Structure
```
backend-interview-simulator/
├── README.md               # User manual & launch guide
├── requirements.txt         # Package dependencies
├── .env.example             # Environment configuration template
├── data/                    # App data directory (auto-created)
│   ├── database.db          # SQLite relational database
│   ├── documents/           # Uploaded RAG references (contains pre-loaded guide)
│   ├── faiss_index/         # Vector index binary (auto-created)
│   └── local_index.json     # Keyword search database (fallback)
├── backend/                 # FastAPI microservice
│   ├── __init__.py
│   ├── main.py              # Endpoint declarations & API middleware
│   ├── database.py          # SQLAlchemy SQLite ORM & Schemas
│   ├── mock_data.py         # Static question bank and offline grader
│   ├── rag_engine.py        # Text chunker, FAISS wrapper, BM25 fallback
│   └── interview_manager.py # LangChain chains & feedback aggregating coaches
└── frontend/                # Streamlit interface
    ├── __init__.py
    └── app.py               # Stateful wizard UI & CSS styling sheets
```

---

## 🛠️ Step-by-Step Execution Guide

### 1. Prerequisite: Python Environment
Ensure Python 3.10+ is installed:
```powershell
python --version
```

### 2. Setup Project & Dependencies
Create a virtual environment and install the required modules:
```powershell
# Create environment
python -m venv venv

# Activate environment (Windows)
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. (Optional) Configure Gemini API
Copy `.env.example` to `.env` and insert your API key:
```powershell
copy .env.example .env
```
Open `.env` and fill:
```
GOOGLE_API_KEY=AIzaSy...
```
*Note: If no API key is specified, the application will notify you in the sidebar and run in **Local Standalone Mode**, utilising keyword heuristics to evaluate answers and compile reports. This ensures the app is fully demonstrable offline.*

---

## 💻 Running the Application

You can execute the application in two ways:

### Option A: Standard Client-Server Mode (Recommended)
This splits the application into a FastAPI backend and a Streamlit frontend.

1. **Start the FastAPI Backend**:
   ```powershell
   python -m uvicorn backend.main:app --reload --port 8000
   ```
2. **Start the Streamlit Frontend** (in a separate terminal window):
   ```powershell
   streamlit run frontend/app.py
   ```
3. Open your browser to `http://localhost:8501` to use the simulator. Open `http://localhost:8000/docs` to access the interactive FastAPI Swagger API documentation.

### Option B: Local Standalone Mode
If you want to quickly test the application with a single server, you can run Streamlit directly. The frontend code is designed to detect if the FastAPI server is offline, and will automatically import the backend modules to read/write database records directly:
```powershell
streamlit run frontend/app.py
```
*(Check the sidebar to verify status: it will display `🟢 API Server Connected` or `🟡 Standalone Mode (API Offline)`).*

---

## 🧪 Verification & Testing Flow

1. **Verify Database**: Once started, a SQLite database file will automatically initialize at `data/database.db`.
2. **Knowledge Base RAG Setup**:
   - Go to the **Knowledge Base (RAG)** tab in the sidebar.
   - Click **Upload and Index Document** (the system will ingest the pre-loaded `backend_interview_prep.md` guide and save the index).
   - Enter a query in the test box (e.g. "Token Bucket" or "GIL") to check that RAG returns correct context.
3. **Conduct an Interview**:
   - Select **Start Interview**, choose **DBMS & SQL** as the role, select **Junior**, enable **Timed Mode**, and click **Start Mock Interview**.
   - Answer the questions in the input field. Observe the counting timer.
   - Submit answers to view scores, sub-metrics, and rubric grading details.
4. **Generate Report**: After the final question, click **Generate Feedback Report** to see your compiled coach recommendations.
5. **Dashboard**: Navigate to **History Dashboard** to view past sessions and review details.
