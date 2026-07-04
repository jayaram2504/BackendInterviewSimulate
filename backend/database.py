# backend/database.py
import datetime
import os
from sqlalchemy import create_engine, Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Compute absolute base directory (project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Ensure database path is unified to project_root/data/database.db if SQLite default is used
env_db_url = os.environ.get("DATABASE_URL")
if env_db_url:
    DATABASE_URL = env_db_url
else:
    # Build absolute path to data directory
    db_file_path = os.path.join(BASE_DIR, "data", "database.db")
    DATABASE_URL = f"sqlite:///{db_file_path}"

# Ensure data directory exists
db_path_str = DATABASE_URL.replace("sqlite:///", "")
# Resolve to absolute path just in case
db_abs_path = os.path.abspath(db_path_str)
data_dir = os.path.dirname(db_abs_path)
if data_dir and not os.path.exists(data_dir):
    os.makedirs(data_dir, exist_ok=True)

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    sessions = relationship("InterviewSession", back_populates="user", cascade="all, delete-orphan")

class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True, index=True)
    role = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)
    is_timed = Column(Boolean, default=False)
    time_limit = Column(Integer, default=120)
    overall_score = Column(Float, nullable=True)
    strengths = Column(Text, nullable=True)
    weaknesses = Column(Text, nullable=True)
    recommendations = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    questions = relationship("InterviewQuestion", back_populates="session", cascade="all, delete-orphan")
    user = relationship("User", back_populates="sessions")

class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    question_id = Column(String, nullable=False)
    question_text = Column(Text, nullable=False)
    user_answer = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    accuracy = Column(Float, nullable=True)
    code_quality = Column(Float, nullable=True)
    optimization = Column(Float, nullable=True)
    communication = Column(Float, nullable=True)
    feedback = Column(Text, nullable=True)
    time_taken = Column(Integer, nullable=True)
    rubric_assessment = Column(Text, nullable=True)  # Store JSON representation of assessment
    rubrics = Column(Text, nullable=True)            # JSON representation of expected rubrics dict
    keywords = Column(Text, nullable=True)           # JSON representation of expected keywords list

    session = relationship("InterviewSession", back_populates="questions")

def init_db():
    Base.metadata.create_all(bind=engine)
    
    # Check if columns exist in tables (for migrations)
    from sqlalchemy import inspect
    import logging
    db_logger = logging.getLogger("backend.database")
    try:
        inspector = inspect(engine)
        if "interview_sessions" in inspector.get_table_names():
            columns = [col["name"] for col in inspector.get_columns("interview_sessions")]
            if "user_id" not in columns:
                db_logger.info("Running database migration: Adding user_id column to interview_sessions table")
                # Using text for raw SQL execution compatibility across versions
                from sqlalchemy import text
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE interview_sessions ADD COLUMN user_id INTEGER REFERENCES users(id)"))
                    
        if "interview_questions" in inspector.get_table_names():
            q_columns = [col["name"] for col in inspector.get_columns("interview_questions")]
            from sqlalchemy import text
            with engine.begin() as conn:
                if "rubrics" not in q_columns:
                    db_logger.info("Running database migration: Adding rubrics column to interview_questions table")
                    conn.execute(text("ALTER TABLE interview_questions ADD COLUMN rubrics TEXT"))
                if "keywords" not in q_columns:
                    db_logger.info("Running database migration: Adding keywords column to interview_questions table")
                    conn.execute(text("ALTER TABLE interview_questions ADD COLUMN keywords TEXT"))
    except Exception as e:
        db_logger.error(f"Database migration failed: {e}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
