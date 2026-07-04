# frontend/app.py
import streamlit as st
import requests
import time
import os
import sys
import uuid
import datetime
import json
import logging

# Ensure project root is in sys.path so we can import backend if needed
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Try loading env variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Check if backend modules are importable for standalone mode
try:
    from backend.database import SessionLocal, InterviewSession, InterviewQuestion, init_db
    from backend.rag_engine import RAGEngine
    from backend.interview_manager import InterviewManager
    from backend.mock_data import get_questions_for_interview
    from sqlalchemy.orm import scoped_session
    LOCAL_MODE_SUPPORTED = True
except ImportError as e:
    LOCAL_MODE_SUPPORTED = False
    logging.warning(f"Local standalone mode import failed: {e}")

# Page config
st.set_page_config(
    page_title="Backend Interview Simulator",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

CSS = """
<style>
/* Clean layout styles, inheriting the default Streamlit theme colors */
.score-badge {
    font-weight: 700;
    padding: 0.25rem 0.75rem;
    border-radius: 20px;
    font-size: 0.85rem;
    display: inline-block;
}
.score-high { background-color: #10b981; color: white; }
.score-mid { background-color: #f59e0b; color: #0f172a; }
.score-low { background-color: #ef4444; color: white; }

.timer-container {
    border: 2px solid #ef4444;
    border-radius: 8px;
    padding: 0.8rem;
    text-align: center;
    color: #ef4444;
    font-weight: 700;
    font-size: 1.25rem;
    margin-bottom: 1rem;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# Host endpoint detection
API_BASE_URL = "http://127.0.0.1:8000"

@st.cache_resource
def check_backend_server():
    """Checks if the FastAPI server is running on port 8000."""
    try:
        r = requests.get(f"{API_BASE_URL}/docs", timeout=1.5)
        if r.status_code == 200:
            return "api"
    except Exception:
        pass
    if LOCAL_MODE_SUPPORTED:
        return "local"
    return "unsupported"

ENGINE_MODE = check_backend_server()

# Sidebar Setup
# Initialize Session state variables
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None
if "current_q_idx" not in st.session_state:
    st.session_state.current_q_idx = 0
if "questions" not in st.session_state:
    st.session_state.questions = []
if "answers" not in st.session_state:
    st.session_state.answers = {}
if "times_taken" not in st.session_state:
    st.session_state.times_taken = {}
if "evaluation_results" not in st.session_state:
    st.session_state.evaluation_results = []
if "final_report" not in st.session_state:
    st.session_state.final_report = None
if "interview_started" not in st.session_state:
    st.session_state.interview_started = False
if "is_timed" not in st.session_state:
    st.session_state.is_timed = False
if "q_start_time" not in st.session_state:
    st.session_state.q_start_time = 0.0
if "time_limit" not in st.session_state:
    st.session_state.time_limit = 120

# ----------------- LOCAL ENGINE DB UTILS -----------------
# Used only when FastAPI backend is offline (standalone mode)
def local_db_query(func):
    """Wrapper to run a DB transaction locally using SQLAlchemy."""
    def wrapper(*args, **kwargs):
        db = SessionLocal()
        try:
            res = func(db, *args, **kwargs)
            db.commit()
            return res
        except Exception as e:
            db.rollback()
            raise e
        finally:
            db.close()
    return wrapper

def hash_password(password: str) -> str:
    import hashlib
    salt = "backend_sim_salt_2026"
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

@local_db_query
def local_register_user(db, username, password):
    from backend.database import User
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise Exception("Username already exists.")
    new_user = User(
        username=username,
        password_hash=hash_password(password)
    )
    db.add(new_user)
    db.commit()
    return {
        "id": new_user.id,
        "username": new_user.username,
        "created_at": new_user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    }

@local_db_query
def local_login_user(db, username, password):
    from backend.database import User
    user = db.query(User).filter(User.username == username).first()
    if not user or user.password_hash != hash_password(password):
        raise Exception("Invalid username or password.")
    return {
        "id": user.id,
        "username": user.username,
        "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S")
    }

@local_db_query
def local_start_session(db, role, difficulty, is_timed, time_limit, user_id=None):
    session_id = str(uuid.uuid4())
    
    # Use RAG/Gemini engine to get questions (defaulting to 5 questions)
    rag = RAGEngine()
    im_manager = InterviewManager(rag)
    questions_data = im_manager.get_questions(role, difficulty, count=5)
    
    db_session = InterviewSession(
        id=session_id, role=role, difficulty=difficulty, is_timed=is_timed, time_limit=time_limit, user_id=user_id
    )
    db.add(db_session)
    
    questions_list = []
    for q in questions_data:
        db_question = InterviewQuestion(
            session_id=session_id,
            question_id=q["id"],
            question_text=q["question"],
            rubrics=json.dumps(q.get("rubrics", {})),
            keywords=json.dumps(q.get("keywords", []))
        )
        db.add(db_question)
        questions_list.append({
            "question_id": q["id"],
            "question_text": q["question"],
            "time_limit": time_limit
        })
    return session_id, questions_list

@local_db_query
def local_submit_answer(db, session_id, question_id, user_answer, time_taken):
    db_session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    db_question = db.query(InterviewQuestion).filter(
        InterviewQuestion.session_id == session_id,
        InterviewQuestion.question_id == question_id
    ).first()
    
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
            
    if not rubrics_dict:
        from backend.mock_data import QUESTIONS
        for diffs in QUESTIONS.get(db_session.role, {}).values():
            for q in diffs:
                if q["id"] == question_id:
                    rubrics_dict = q.get("rubrics", {})
                    keywords_list = q.get("keywords", [])
                    break
                
    rag = RAGEngine()
    im_manager = InterviewManager(rag)
    
    eval_result = im_manager.evaluate_answer(
        question_id=question_id,
        question_text=db_question.question_text,
        role=db_session.role,
        difficulty=db_session.difficulty,
        rubrics_dict=rubrics_dict,
        user_answer=user_answer,
        keywords_list=keywords_list
    )
    
    db_question.user_answer = user_answer
    db_question.score = eval_result["score"]
    db_question.accuracy = eval_result["accuracy"]
    db_question.code_quality = eval_result["code_quality"]
    db_question.optimization = eval_result["optimization"]
    db_question.communication = eval_result["communication"]
    db_question.feedback = eval_result["feedback"]
    db_question.time_taken = time_taken
    db_question.rubric_assessment = json.dumps(eval_result["rubric_assessment"])
    
    return eval_result

@local_db_query
def local_finish_session(db, session_id):
    db_session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    questions = db.query(InterviewQuestion).filter(InterviewQuestion.session_id == session_id).all()
    
    rag = RAGEngine()
    im_manager = InterviewManager(rag)
    report_data = im_manager.generate_interview_report(
        role=db_session.role, difficulty=db_session.difficulty, question_records=questions
    )
    
    db_session.overall_score = report_data["overall_score"]
    db_session.strengths = report_data["strengths"]
    db_session.weaknesses = report_data["weaknesses"]
    db_session.recommendations = report_data["recommendations"]
    
    return report_data

@local_db_query
def local_get_history(db, user_id=None):
    query = db.query(InterviewSession)
    if user_id is not None:
        query = query.filter(InterviewSession.user_id == user_id)
    sessions = query.order_by(InterviewSession.created_at.desc()).all()
    return [{
        "id": s.id,
        "role": s.role,
        "difficulty": s.difficulty,
        "is_timed": s.is_timed,
        "overall_score": s.overall_score,
        "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for s in sessions]

@local_db_query
def local_get_session_details(db, session_id):
    s = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not s:
        return None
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

# ----------------- LOGIN / AUTHENTICATION WALL -----------------
if not st.session_state.logged_in:
    st.markdown(
        """
        <h1 style='text-align: center; color: #38bdf8;'>
            Backend Interview Simulator
        </h1>
        <h4 style='text-align: center; color: #94a3b8;'>
            GenAI-Powered Technical Assessment Platform for Backend Developers
        </h4>
        """,
        unsafe_allow_html=True
    )
    
    col_center1, col_center2, col_center3 = st.columns([1, 2, 1])
    with col_center2:
        auth_mode = st.tabs(["🔑 Sign In", "📝 Create Account"])
        
        with auth_mode[0]:
            with st.container(border=True):
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Username</h3>", unsafe_allow_html=True)
                login_username = st.text_input("", key="login_username_input", label_visibility="collapsed")
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Password</h3>", unsafe_allow_html=True)
                login_password = st.text_input("", type="password", key="login_password_input", label_visibility="collapsed")
                
                st.write("")
                if st.button("Access Simulator", key="login_btn", use_container_width=True):
                    if not login_username or not login_password:
                        st.error("Please fill in both fields.")
                    else:
                        if ENGINE_MODE == "api":
                            try:
                                r = requests.post(f"{API_BASE_URL}/api/login", json={
                                    "username": login_username,
                                    "password": login_password
                                })
                                if r.status_code == 200:
                                    res = r.json()
                                    st.session_state.logged_in = True
                                    st.session_state.username = res["username"]
                                    st.session_state.user_id = res["id"]
                                    st.success("Access Granted! Loading dashboard...")
                                    time.sleep(0.5)
                                    st.rerun()
                                else:
                                    st.error("Invalid username or password.")
                            except Exception as e:
                                st.error(f"API Connection error: {e}")
                        elif ENGINE_MODE == "local":
                            try:
                                res = local_login_user(login_username, login_password)
                                st.session_state.logged_in = True
                                st.session_state.username = res["username"]
                                st.session_state.user_id = res["id"]
                                st.success("Access Granted! Loading dashboard...")
                                time.sleep(0.5)
                                st.rerun()
                            except Exception as e:
                                st.error(f"Login failed: {e}")
            
        with auth_mode[1]:
            with st.container(border=True):
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Choose Username</h3>", unsafe_allow_html=True)
                reg_username = st.text_input("", key="reg_username_input", label_visibility="collapsed")
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Choose Password</h3>", unsafe_allow_html=True)
                reg_password = st.text_input("", type="password", key="reg_password_input", label_visibility="collapsed")
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Confirm Password</h3>", unsafe_allow_html=True)
                reg_password_confirm = st.text_input("", type="password", key="reg_password_confirm_input", label_visibility="collapsed")
                
                st.write("")
                if st.button("Register Profile", key="reg_btn", use_container_width=True):
                    if not reg_username or not reg_password:
                        st.error("Please fill in all fields.")
                    elif reg_password != reg_password_confirm:
                        st.error("Passwords do not match.")
                    else:
                        if ENGINE_MODE == "api":
                            try:
                                r = requests.post(f"{API_BASE_URL}/api/register", json={
                                    "username": reg_username,
                                    "password": reg_password
                                })
                                if r.status_code == 200:
                                    res = r.json()
                                    st.session_state.logged_in = True
                                    st.session_state.username = res["username"]
                                    st.session_state.user_id = res["id"]
                                    st.success("Account created! Logging in...")
                                    time.sleep(0.5)
                                    st.rerun()
                                else:
                                    st.error(f"Registration failed: {r.json().get('detail', 'Username might be taken.')}")
                            except Exception as e:
                                st.error(f"API Connection error: {e}")
                        elif ENGINE_MODE == "local":
                            try:
                                res = local_register_user(reg_username, reg_password)
                                st.session_state.logged_in = True
                                st.session_state.username = res["username"]
                                st.session_state.user_id = res["id"]
                                st.success("Account created! Logging in...")
                                time.sleep(0.5)
                                st.rerun()
                            except Exception as e:
                                st.error(f"Registration failed: {e}")
    st.stop()

# ----------------- SIDEBAR & NAVIGATION (LOGGED IN ONLY) -----------------
st.sidebar.markdown(f"<div style='text-align: center; margin-bottom: 1.5rem;'><span style='color: #94a3b8;'>Candidate Profile</span><br><b style='color: #38bdf8; font-size: 1.2rem;'>👤 {st.session_state.username}</b></div>", unsafe_allow_html=True)
st.sidebar.markdown("<h2 style='text-align: center; color: #38bdf8;'>⚙️ Settings</h2>", unsafe_allow_html=True)

# API Mode Badge
if ENGINE_MODE == "api":
    st.sidebar.success("🟢 API Server Connected")
elif ENGINE_MODE == "local":
    st.sidebar.warning("🟡 Standalone Mode (API Offline)")
    # Initialize DB automatically in local mode
    try:
        init_db()
    except Exception as e:
        st.sidebar.error(f"DB Init failed: {e}")
else:
    st.sidebar.error("🔴 Error: Run backend server or install dependencies!")
    st.error("Missing local packages or API server offline. Check dependencies in requirements.txt.")

# Input for Gemini API Key
# api_key = st.sidebar.text_input("Google Gemini API Key", type="password", 
#                                 value=os.environ.get("GOOGLE_API_KEY", ""),
#                                 help="Optional: If left blank, falls back to a smart offline keyword/rubric matcher.")

# if api_key:
#     os.environ["GOOGLE_API_KEY"] = api_key

# Page navigation
menu_options = ["🏠 Start Interview", "📊 History Dashboard", "📚 Knowledge Base (RAG)"]
page_selection = st.sidebar.selectbox("Navigate To", menu_options)

st.sidebar.write("---")
if st.sidebar.button("🚪 Log Out", key="logout_sidebar_btn"):
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.user_id = None
    st.session_state.interview_started = False
    st.session_state.active_session_id = None
    st.rerun()

# ----------------- ROUTING LOGIC -----------------

# Page 1: Start Interview (Configuration & Active Sim)
if page_selection == "🏠 Start Interview":
    st.title("Backend Interview Simulator")
    
    if not st.session_state.interview_started:
        st.write("Select your target role, seniority level, and challenge mode. The simulator uses advanced GenAI retrieval to grade your answers against professional backend engineering rubrics.")
        
        # Ingest alert if first start
        if not os.path.exists("data/local_index.json") and ENGINE_MODE != "unsupported":
            st.info("ℹ️ Knowledge base needs initialization. You can load documentation in the 'Knowledge Base' tab.")

        col1, col2 = st.columns(2)
        with col1:
            role = st.selectbox("Select Target Role", ["API Development", "DBMS & SQL", "System Design", "Python & Backend"])
            difficulty = st.selectbox("Experience Level", ["Junior", "Mid-Level", "Senior"])
        with col2:
            is_timed = st.checkbox("Timed Mode Challenge", value=True, help="Places a time limit on each answer to simulate pressure.")
            time_limit = st.slider("Time Limit per Question (seconds)", min_value=30, max_value=300, value=120, step=10, disabled=not is_timed)
            
        st.write("---")
        
        if st.button("🚀 Start Mock Interview"):
            with st.spinner("Initializing questions and establishing session database..."):
                # Save the user-entered time limit to session state
                st.session_state.time_limit = time_limit
                if ENGINE_MODE == "api":
                    try:
                        r = requests.post(f"{API_BASE_URL}/api/start", json={
                            "role": role,
                            "difficulty": difficulty,
                            "is_timed": is_timed,
                            "time_limit": time_limit,
                            "user_id": st.session_state.user_id
                        })
                        if r.status_code == 200:
                            data = r.json()
                            st.session_state.active_session_id = data["session_id"]
                            st.session_state.questions = data["questions"]
                            st.session_state.is_timed = data.get("is_timed", is_timed)
                            st.session_state.time_limit = data.get("time_limit", time_limit)
                            st.session_state.interview_started = True
                            st.session_state.current_q_idx = 0
                            st.session_state.answers = {}
                            st.session_state.times_taken = {}
                            st.session_state.evaluation_results = []
                            st.session_state.final_report = None
                            st.session_state.q_start_time = time.time()
                            st.rerun()
                        else:
                            st.error(f"Failed to start API session: {r.text}")
                    except Exception as e:
                        st.error(f"API Connection error: {e}")
                elif ENGINE_MODE == "local":
                    try:
                        sess_id, qs_list = local_start_session(role, difficulty, is_timed, time_limit, user_id=st.session_state.user_id)
                        st.session_state.active_session_id = sess_id
                        st.session_state.questions = qs_list
                        st.session_state.is_timed = is_timed
                        st.session_state.time_limit = time_limit
                        st.session_state.interview_started = True
                        st.session_state.current_q_idx = 0
                        st.session_state.answers = {}
                        st.session_state.times_taken = {}
                        st.session_state.evaluation_results = []
                        st.session_state.final_report = None
                        st.session_state.q_start_time = time.time()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Database error: {e}")
    else:
        # Active interview screen
        q_idx = st.session_state.current_q_idx
        total_qs = len(st.session_state.questions)
        
        if q_idx < total_qs:
            q_data = st.session_state.questions[q_idx]
            
            # Header
            st.markdown(f"### 📝 Question {q_idx + 1} of {total_qs}", unsafe_allow_html=True)
            
            # Progress bar
            progress_val = (q_idx) / total_qs
            st.progress(progress_val)
            
            # Question Card
            with st.container(border=True):
                st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Technical Question</h3>", unsafe_allow_html=True)
                st.write(q_data['question_text'])
            
            # Dynamic Timer Logic (Timed Mode)
            time_limit = st.session_state.get("time_limit", q_data.get("time_limit", 120))
            elapsed = time.time() - st.session_state.q_start_time
            remaining = int(time_limit - elapsed)
            
            # Visual Timer (Timed Mode Only)
            if st.session_state.is_timed:
                if remaining > 0:
                    countdown_html = f"""
                    <div id="timer-box" style="font-family: system-ui, -apple-system, sans-serif; border: 2px solid #3b82f6; border-radius: 8px; padding: 0.8rem; text-align: center; color: #3b82f6; font-weight: 700; font-size: 1.25rem; margin-bottom: 1rem;">
                        ⏱️ Time Remaining: <span id="time-display">{remaining}</span>s
                    </div>
                    <script>
                        let timeLeft = {remaining};
                        const display = document.getElementById("time-display");
                        const timerBox = document.getElementById("timer-box");
                        const interval = setInterval(() => {{
                            timeLeft--;
                            if (timeLeft <= 0) {{
                                clearInterval(interval);
                                timerBox.style.borderColor = "#ef4444";
                                timerBox.style.color = "#ef4444";
                                timerBox.innerHTML = "🚨 Time's Up! Please submit your answer now.";
                            }} else {{
                                display.innerText = timeLeft;
                                if (timeLeft < 15) {{
                                    timerBox.style.borderColor = "#ef4444";
                                    timerBox.style.color = "#ef4444";
                                	}}
                            }}
                        }}, 1000);
                    </script>
                    """
                    st.components.v1.html(countdown_html, height=65)
                else:
                    st.markdown("<div class='timer-container' style='border-color: #ef4444; color: #ef4444;'>🚨 Time's Up! Please submit your answer now.</div>", unsafe_allow_html=True)
                
            # Input Text area
            placeholder = "Provide a comprehensive answer. Include SQL, REST patterns, Python code snippets, or system design diagrams in ASCII where relevant."
            st.markdown("<h3 style='font-weight: 900; margin-bottom: 0px;'>Your Response</h3>", unsafe_allow_html=True)
            user_ans = st.text_area("", key=f"q_input_{q_idx}", placeholder=placeholder, height=250, label_visibility="collapsed")
            
            # Action Buttons
            col_b1, col_b2 = st.columns([4, 1])
            
            with col_b1:
                submit_clicked = st.button("✔️ Submit Answer")
            with col_b2:
                skip_clicked = st.button("⏭️ Skip / Time out")

            # Check if submit clicked or manual skip/timeout
            is_timeout = False
            if st.session_state.is_timed:
                elapsed = time.time() - st.session_state.q_start_time
                is_timeout = elapsed > (time_limit + 2) # 2 seconds grace period

            if submit_clicked or skip_clicked:
                if submit_clicked:
                    final_answer = user_ans if user_ans.strip() else "Candidate did not submit an answer or timed out."
                else:
                    final_answer = "Candidate did not submit an answer or timed out."
                time_taken = int(min(time_limit, elapsed)) if st.session_state.is_timed else 0
                
                # Save answer
                st.session_state.answers[q_data["question_id"]] = final_answer
                st.session_state.times_taken[q_data["question_id"]] = time_taken
                
                submit_success = False
                with st.spinner("Evaluating response against rubrics and reference architecture database..."):
                    if ENGINE_MODE == "api":
                        try:
                            r = requests.post(f"{API_BASE_URL}/api/submit", json={
                                "session_id": st.session_state.active_session_id,
                                "question_id": q_data["question_id"],
                                "user_answer": final_answer,
                                "time_taken": time_taken
                            })
                            if r.status_code == 200:
                                st.session_state.evaluation_results.append(r.json())
                                submit_success = True
                            else:
                                st.error(f"Evaluation error: {r.text}")
                                time.sleep(2.0)
                        except Exception as e:
                            st.error(f"API connection error: {e}")
                            time.sleep(2.0)
                    elif ENGINE_MODE == "local":
                        try:
                            res = local_submit_answer(
                                st.session_state.active_session_id, q_data["question_id"], final_answer, time_taken
                            )
                            st.session_state.evaluation_results.append(res)
                            submit_success = True
                        except Exception as e:
                            st.error(f"Local DB Error: {e}")
                            time.sleep(2.0)
                            
                if submit_success or skip_clicked:
                    # Move to next question
                    st.session_state.current_q_idx += 1
                    st.session_state.q_start_time = time.time()
                    st.rerun()
                
        else:
            # End of questions: generate report
            st.markdown("### 🎉 Interview Completed!", unsafe_allow_html=True)
            st.write("All questions have been evaluated. Click the button below to assemble your comprehensive feedback, rubric grading sheets, and technical coach recommendations.")
            
            if st.button("📊 Generate Feedback Report"):
                with st.spinner("Compiling transcript and drafting AI suggestions..."):
                    if ENGINE_MODE == "api":
                        try:
                            r = requests.post(f"{API_BASE_URL}/api/finish", json={
                                "session_id": st.session_state.active_session_id
                            })
                            if r.status_code == 200:
                                st.session_state.final_report = r.json()
                                st.session_state.interview_started = False
                                st.session_state.active_session_id = None
                                st.rerun()
                            else:
                                st.error(f"Error compiling report: {r.text}")
                        except Exception as e:
                            st.error(f"API connection error: {e}")
                    elif ENGINE_MODE == "local":
                        try:
                            res = local_finish_session(st.session_state.active_session_id)
                            st.session_state.final_report = res
                            st.session_state.interview_started = False
                            st.session_state.active_session_id = None
                            st.rerun()
                        except Exception as e:
                            st.error(f"Local DB error: {e}")
                            
    # Display the final report if generated in this state
    if st.session_state.final_report:
        rep = st.session_state.final_report
        st.balloons()
        
        with st.container(border=True):
            col1, col2 = st.columns([1, 4])
            with col1:
                score_val = f"{rep['overall_score']}%" if rep.get('overall_score') is not None else "N/A"
                st.metric("Overall Score", score_val)
            with col2:
                st.markdown(f"#### 🎓 Technical Coach Assessment Report", unsafe_allow_html=True)
                st.write("We evaluated your code structure, caching, normalization, and optimization practices against industry standard backend metrics.")
        
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### 💪 Key Strengths")
            st.markdown(rep["strengths"])
        with c2:
            st.markdown("#### 🔍 Areas of Improvement")
            st.markdown(rep["weaknesses"])
            
        st.markdown("---")
        st.markdown("#### 📚 Recommended Topics & Resources")
        st.markdown(rep["recommendations"])
        
        # Reset button
        if st.button("🔄 Start a New Interview"):
            st.session_state.final_report = None
            st.rerun()

# Page 2: History Dashboard
# Page 2: History Dashboard
elif page_selection == "📊 History Dashboard":

    st.title("📊 History Dashboard")
    st.write("Review results, scores, feedback, and interview performance from previous sessions.")

    history = []

    # ---------------- LOAD HISTORY ----------------
    try:

        if ENGINE_MODE == "api":

            response = requests.get(
                f"{API_BASE_URL}/api/history",
                params={
                    "user_id": st.session_state.user_id
                }
            )

            if response.status_code == 200:
                history = response.json()
            else:
                st.error("Failed to load interview history.")

        elif ENGINE_MODE == "local":

            history = local_get_history(
                user_id=st.session_state.user_id
            )

    except Exception as e:
        st.error(f"History loading error: {e}")

    # ---------------- EMPTY HISTORY ----------------
    if not history:

        st.info(
            "No interview sessions found. Start a new interview."
        )

    else:

        # ---------------- SESSION LOOP ----------------
        for item in history:

            overall = item.get("overall_score")

            score_display = (
                f"{overall}%"
                if overall is not None
                else "Incomplete"
            )

            created_time = item.get("created_at", "Unknown Date")

            with st.expander(
                f"📅 {created_time} | 💼 {item['role']} | 🎯 {item['difficulty']} | 🏆 {score_display}"
            ):

                details = None

                # ---------------- LOAD SESSION DETAILS ----------------
                try:

                    if ENGINE_MODE == "api":

                        r = requests.get(
                            f"{API_BASE_URL}/api/history/{item['id']}"
                        )

                        if r.status_code == 200:
                            details = r.json()
                        else:
                            st.error("Failed to load session details.")

                    elif ENGINE_MODE == "local":

                        details = local_get_session_details(
                            item["id"]
                        )

                except Exception as e:
                    st.error(f"Details loading error: {e}")

                # ---------------- DISPLAY DETAILS ----------------
                if details:

                    st.markdown("## 📊 Session Overview")

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric(
                            "Overall Score",
                            f"{details.get('overall_score', 0)}%"
                        )

                    with col2:
                        st.metric(
                            "Role",
                            details.get("role", "N/A")
                        )

                    with col3:
                        st.metric(
                            "Difficulty",
                            details.get("difficulty", "N/A")
                        )

                    with col4:
                        st.metric(
                            "Date & Time",
                            details.get("created_at", "N/A")
                        )

                    st.markdown("---")

                    # ---------------- STRENGTHS & WEAKNESSES ----------------
                    c1, c2 = st.columns(2)

                    with c1:

                        st.markdown("### 💪 Strengths")

                        st.markdown(
                            details.get(
                                "strengths"
                            ) or "No strengths available."
                        )

                    with c2:

                        st.markdown("### 🔍 Weaknesses")

                        st.markdown(
                            details.get(
                                "weaknesses"
                            ) or "No weaknesses available."
                        )

                    st.markdown("### 📚 Recommendations")

                    st.markdown(
                        details.get(
                            "recommendations"
                        ) or "No recommendations available."
                    )

                    st.markdown("---")

                    # ---------------- QUESTION BREAKDOWN ----------------
                    st.markdown("## ❓ Question Breakdown")

                    questions = details.get("questions", [])

                    if not questions:
                        st.warning("No question records found.")

                    for idx, q in enumerate(questions):

                        # SAFE VALUES
                        question_text = q.get(
                            "question_text"
                        ) or "Question not available"

                        user_answer = q.get(
                            "user_answer"
                        )

                        if not user_answer:
                            user_answer = "No answer submitted."

                        feedback = q.get(
                            "feedback"
                        )

                        if not feedback:
                            feedback = "No feedback available."

                        rubric = q.get(
                            "rubric_assessment",
                            {}
                        )

                        if isinstance(rubric, str):

                            try:
                                rubric = json.loads(rubric)
                            except:
                                rubric = {}

                        with st.container(border=True):
                            st.markdown(
                                f"### Question {idx+1}"
                            )

                            st.write(question_text)

                            st.caption(
                                f"⏱️ Time Taken: {q.get('time_taken', 0)} seconds"
                            )

                            # ---------------- ANSWER ----------------
                            st.markdown("#### 📝 Your Submitted Answer")

                            st.code(
                                user_answer,
                                language="text"
                            )

                            # ---------------- SCORES ----------------
                            s1, s2, s3, s4, s5 = st.columns(5)

                            s1.metric(
                                "Overall",
                                q.get("score") or 0
                            )

                            s2.metric(
                                "Accuracy",
                                q.get("accuracy") or 0
                            )

                            s3.metric(
                                "Code",
                                q.get("code_quality") or 0
                            )

                            s4.metric(
                                "Optimization",
                                q.get("optimization") or 0
                            )

                            s5.metric(
                                "Communication",
                                q.get("communication") or 0
                            )

                            # ---------------- FEEDBACK ----------------
                            st.markdown("#### 📌 Interviewer Feedback")

                            st.info(feedback)

                            # ---------------- RUBRIC ----------------
                            if rubric:

                                st.markdown(
                                    "#### 📋 Rubric Assessment"
                                )

                                for rk, rv in rubric.items():

                                    st.write(
                                        f"• **{rk}**: {rv}"
                                    )

                    st.success(
                        "Interview session loaded successfully."
                    )

# Page 3: Knowledge Base Management (RAG)
elif page_selection == "📚 Knowledge Base (RAG)":
    st.markdown("<div class='title-gradient'>Knowledge Base & RAG Index</div>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle-desc'>Upload interview guides, database manuals, system design docs, or company rubrics to customize the evaluation logic.</p>", unsafe_allow_html=True)
    
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("#### 📁 Upload Reference Materials")
    st.write("Supported formats: `.txt`, `.md`, `.pdf`. Custom docs are indexed into the FAISS/BM25 retrieval engine.")
    
    uploaded_file = st.file_uploader("Choose a file", type=["txt", "md", "pdf"])
    
    if uploaded_file is not None:
        if st.button("📤 Upload and Index Document"):
            # Save file locally first
            filename = uploaded_file.name
            filepath = os.path.join("data", "documents", filename)
            
            with open(filepath, "wb") as f:
                f.write(uploaded_file.getbuffer())
                
            st.success(f"Saved {filename} to database storage.")
            
            # Trigger ingestion
            with st.spinner("Processing document chunks and rebuilding indexing structure..."):
                if ENGINE_MODE == "api":
                    try:
                        r = requests.post(f"{API_BASE_URL}/api/admin/ingest")
                        if r.status_code == 200:
                            st.success(r.json()["message"])
                        else:
                            st.error(f"Ingestion failed: {r.text}")
                    except Exception as e:
                        st.error(f"API server error: {e}")
                elif ENGINE_MODE == "local":
                    try:
                        rag = RAGEngine()
                        rag.api_key = os.environ.get("GOOGLE_API_KEY", "")
                        rag.initialize_engine()
                        chunk_count = rag.ingest_documents()
                        st.success(f"Standalone Mode: Successfully indexed {chunk_count} chunks.")
                    except Exception as e:
                        st.error(f"Local Ingestion failed: {e}")
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Show currently indexed documents
    st.markdown("#### 📋 Currently Indexed Documents")
    if os.path.exists("data/documents"):
        files = os.listdir("data/documents")
        if files:
            for f in files:
                st.write(f"- 📄 `{f}`")
        else:
            st.info("No custom files uploaded yet. The system is currently using built-in mock rubrics.")
    else:
        st.info("No custom files uploaded yet. The system is currently using built-in mock rubrics.")
        
    st.markdown("---")
    