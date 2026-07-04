# backend/main.py
import sys
import os

# Dynamically add backend and root directory to sys.path to resolve imports cleanly
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import uuid
import json
import logging
from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import List, Optional

try:
    from database import init_db, get_db, InterviewSession, InterviewQuestion, User
    from rag_engine import RAGEngine
    from interview_manager import InterviewManager
    from mock_data import get_questions_for_interview
except ImportError:
    from backend.database import init_db, get_db, InterviewSession, InterviewQuestion, User
    from backend.rag_engine import RAGEngine
    from backend.interview_manager import InterviewManager
    from backend.mock_data import get_questions_for_interview

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("backend.main")

# Initialize database
init_db()

# Initialize components
rag_engine = RAGEngine()
interview_manager = InterviewManager(rag_engine)

app = FastAPI(
    title="Backend Interview Simulator API",
    description="REST backend for mock interview question delivery, RAG retrieval, and AI grading.",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas
class UserRegister(BaseModel):
    username: str = Field(..., description="Unique username")
    password: str = Field(..., description="Plain-text password")

class UserLogin(BaseModel):
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")

class UserResponse(BaseModel):
    id: int
    username: str
    created_at: str

class StartSessionRequest(BaseModel):
    role: str = Field(..., description="Role category: API Development, DBMS & SQL, System Design, Python & Backend")
    difficulty: str = Field(..., description="Difficulty: Junior, Mid-Level, Senior")
    is_timed: bool = Field(False, description="Whether the interview is timed")
    time_limit: int = Field(120, description="Time limit per question in seconds")
    user_id: Optional[int] = Field(None, description="Optional associated user ID")

class QuestionSummarySchema(BaseModel):
    question_id: str
    question_text: str
    time_limit: int

class StartSessionResponse(BaseModel):
    session_id: str
    role: str
    difficulty: str
    is_timed: bool
    time_limit: int
    questions: List[QuestionSummarySchema]

class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    user_answer: str
    time_taken: int

class SubmitAnswerResponse(BaseModel):
    score: float
    accuracy: float
    code_quality: float
    optimization: float
    communication: float
    feedback: str
    rubric_assessment: dict

class FinishSessionRequest(BaseModel):
    session_id: str

class FinalReportResponse(BaseModel):
    session_id: str
    overall_score: float
    strengths: str
    weaknesses: str
    recommendations: str

class SessionListResponse(BaseModel):
    id: str
    role: str
    difficulty: str
    is_timed: bool
    overall_score: Optional[float] = None
    created_at: str

# Endpoints
@app.post("/api/start", response_model=StartSessionResponse)
def start_session(req: StartSessionRequest, db: Session = Depends(get_db)):
    """Starts a new mock interview session and initializes questions in the database."""
    session_id = str(uuid.uuid4())
    
    # 1. Fetch questions for the selected role & difficulty (defaulting to 5 questions)
    questions_data = interview_manager.get_questions(req.role, req.difficulty, count=5)
    if not questions_data:
        raise HTTPException(status_code=404, detail="No questions found for the selected criteria.")
        
    # 2. Store session in DB
    db_session = InterviewSession(
        id=session_id,
        role=req.role,
        difficulty=req.difficulty,
        is_timed=req.is_timed,
        time_limit=req.time_limit,
        user_id=req.user_id
    )
    db.add(db_session)
    
    # 3. Create question records in DB
    questions_response = []
    for idx, q in enumerate(questions_data):
        db_question = InterviewQuestion(
            session_id=session_id,
            question_id=q["id"],
            question_text=q["question"],
            time_taken=0,
            rubrics=json.dumps(q.get("rubrics", {})),
            keywords=json.dumps(q.get("keywords", []))
        )
        db.add(db_question)
        questions_response.append(
            QuestionSummarySchema(
                question_id=q["id"],
                question_text=q["question"],
                time_limit=req.time_limit
            )
        )
        
    db.commit()
    logger.info(f"Started new session {session_id} with {len(questions_response)} questions.")
    
    return StartSessionResponse(
        session_id=session_id,
        role=req.role,
        difficulty=req.difficulty,
        is_timed=req.is_timed,
        time_limit=req.time_limit,
        questions=questions_response
    )

@app.post("/api/submit", response_model=SubmitAnswerResponse)
def submit_answer(req: SubmitAnswerRequest, db: Session = Depends(get_db)):
    """Submits the answer for a single question, grades it via LLM/Fallback, and saves to DB."""
    # Find session
    db_session = db.query(InterviewSession).filter(InterviewSession.id == req.session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    # Find question record
    db_question = db.query(InterviewQuestion).filter(
        InterviewQuestion.session_id == req.session_id,
        InterviewQuestion.question_id == req.question_id
    ).first()
    
    if not db_question:
        raise HTTPException(status_code=404, detail="Question not found in this session.")
        
    # Get rubrics and keywords for the question from DB or static mock data
    rubrics_dict = {}
    keywords_list = []
    
    if db_question.rubrics:
        try:
            rubrics_dict = json.loads(db_question.rubrics)
        except Exception:
            pass
    if db_question.keywords:
        try:
            keywords_list = json.loads(db_question.keywords)
        except Exception:
            pass
            
    # Fallback to static mock data if rubrics not found in DB (for backward compatibility)
    if not rubrics_dict:
        from backend.mock_data import QUESTIONS
        for diffs in QUESTIONS.get(db_session.role, {}).values():
            for q in diffs:
                if q["id"] == req.question_id:
                    rubrics_dict = q.get("rubrics", {})
                    keywords_list = q.get("keywords", [])
                    break
                
    # Evaluate the answer
    eval_result = interview_manager.evaluate_answer(
        question_id=req.question_id,
        question_text=db_question.question_text,
        role=db_session.role,
        difficulty=db_session.difficulty,
        rubrics_dict=rubrics_dict,
        user_answer=req.user_answer,
        keywords_list=keywords_list
    )
    
    # Update question record in DB
    db_question.user_answer = req.user_answer
    db_question.score = eval_result["score"]
    db_question.accuracy = eval_result["accuracy"]
    db_question.code_quality = eval_result["code_quality"]
    db_question.optimization = eval_result["optimization"]
    db_question.communication = eval_result["communication"]
    db_question.feedback = eval_result["feedback"]
    db_question.time_taken = req.time_taken
    db_question.rubric_assessment = json.dumps(eval_result["rubric_assessment"])
    
    db.commit()
    logger.info(f"Submitted answer for session {req.session_id}, question {req.question_id}. Score: {db_question.score}")
    
    return SubmitAnswerResponse(
        score=eval_result["score"],
        accuracy=eval_result["accuracy"],
        code_quality=eval_result["code_quality"],
        optimization=eval_result["optimization"],
        communication=eval_result["communication"],
        feedback=eval_result["feedback"],
        rubric_assessment=eval_result["rubric_assessment"]
    )

@app.post("/api/finish", response_model=FinalReportResponse)
def finish_session(req: FinishSessionRequest, db: Session = Depends(get_db)):
    """Finishes the interview session, generates the final review/coaching report, and returns it."""
    db_session = db.query(InterviewSession).filter(InterviewSession.id == req.session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    questions = db.query(InterviewQuestion).filter(InterviewQuestion.session_id == req.session_id).all()
    
    # Generate aggregate report
    report_data = interview_manager.generate_interview_report(
        role=db_session.role,
        difficulty=db_session.difficulty,
        question_records=questions
    )
    
    # Save overall details
    db_session.overall_score = report_data["overall_score"]
    db_session.strengths = report_data["strengths"]
    db_session.weaknesses = report_data["weaknesses"]
    db_session.recommendations = report_data["recommendations"]
    
    db.commit()
    logger.info(f"Finished session {req.session_id}. Overall Score: {db_session.overall_score}")
    
    return FinalReportResponse(
        session_id=req.session_id,
        overall_score=db_session.overall_score,
        strengths=db_session.strengths,
        weaknesses=db_session.weaknesses,
        recommendations=db_session.recommendations
    )

@app.get("/api/history", response_model=List[SessionListResponse])
def get_history(user_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    """Retrieves all past interview sessions, optionally filtered by user_id."""
    query = db.query(InterviewSession)
    if user_id is not None:
        query = query.filter(InterviewSession.user_id == user_id)
    sessions = query.order_by(InterviewSession.created_at.desc()).all()
    result = []
    for s in sessions:
        result.append(
            SessionListResponse(
                id=s.id,
                role=s.role,
                difficulty=s.difficulty,
                is_timed=s.is_timed,
                overall_score=s.overall_score,
                created_at=s.created_at.strftime("%Y-%m-%d %H:%M:%S")
            )
        )
    return result

@app.get("/api/history/{session_id}")
def get_session_details(session_id: str, db: Session = Depends(get_db)):
    """Retrieves all details for a given past session including all graded questions."""
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    questions = db.query(InterviewQuestion).filter(InterviewQuestion.session_id == session_id).all()
    
    qs_list = []
    for q in questions:
        qs_list.append({
            "question_id": q.question_id,
            "question_text": q.question_text,
            "user_answer": q.user_answer,
            "score": q.score,
            "accuracy": q.accuracy,
            "code_quality": q.code_quality,
            "optimization": q.optimization,
            "communication": q.communication,
            "feedback": q.feedback,
            "time_taken": q.time_taken,
            "rubric_assessment": json.loads(q.rubric_assessment) if q.rubric_assessment else {}
        })
        
    return {
        "session_id": s.id,
        "role": s.role,
        "difficulty": s.difficulty,
        "is_timed": s.is_timed,
        "time_limit": s.time_limit,
        "overall_score": s.overall_score,
        "strengths": s.strengths,
        "weaknesses": s.weaknesses,
        "recommendations": s.recommendations,
        "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "questions": qs_list
    }

@app.post("/api/admin/ingest")
def ingest_documents(db: Session = Depends(get_db)):
    """Triggers knowledge base re-indexing of documents in data/documents."""
    try:
        # Re-init API key from environment dynamically
        rag_engine.api_key = os.environ.get("GOOGLE_API_KEY", "")
        rag_engine.initialize_engine()
        chunk_count = rag_engine.ingest_documents()
        return {"status": "success", "message": f"Successfully indexed {chunk_count} chunks."}
    except Exception as e:
        logger.error(f"Error during ingestion: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

@app.post("/api/admin/upload_doc")
async def upload_document(file: UploadFile = File(...)):
    """Saves a document to data/documents/ for RAG ingestion."""
    filename = file.filename
    # Clean filename
    filename = "".join([c for c in filename if c.isalpha() or c.isdigit() or c in ['.','_','-']]).strip()
    
    if not (filename.endswith(".txt") or filename.endswith(".md") or filename.endswith(".pdf")):
        raise HTTPException(status_code=400, detail="Only .txt, .md, and .pdf files are supported.")
        
    filepath = os.path.join("data", "documents", filename)
    
    try:
        with open(filepath, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        return {"status": "success", "filename": filename, "filepath": filepath}
    except Exception as e:
        logger.error(f"Failed to upload file {filename}: {e}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")

# Password Hashing Helper
import hashlib

def hash_password(password: str) -> str:
    salt = "backend_sim_salt_2026"
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

@app.post("/api/register", response_model=UserResponse)
def register_user(req: UserRegister, db: Session = Depends(get_db)):
    """Registers a new user."""
    existing = db.query(User).filter(User.username == req.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists.")
        
    new_user = User(
        username=req.username,
        password_hash=hash_password(req.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return UserResponse(
        id=new_user.id,
        username=new_user.username,
        created_at=new_user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    )

@app.post("/api/login", response_model=UserResponse)
def login_user(req: UserLogin, db: Session = Depends(get_db)):
    """Authenticates a user."""
    user = db.query(User).filter(User.username == req.username).first()
    if not user or user.password_hash != hash_password(req.password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
        
    return UserResponse(
        id=user.id,
        username=user.username,
        created_at=user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    )
