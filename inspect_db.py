import sqlite3
import json

db_path = "C:\\Users\\jayat\\backend-interview-simulator\\backend\\data\\database.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("SELECT id, session_id, question_id, user_answer, score FROM interview_questions;")
questions = cursor.fetchall()
print("Total interview questions:", len(questions))
for q in questions[:10]:
    print("ID:", q[0], "Sess:", q[1], "QId:", q[2], "Score:", q[4])
    print("Answer:", repr(q[3]))
    print("-" * 30)

cursor.execute("SELECT id, role, difficulty, overall_score, strengths FROM interview_sessions;")
sessions = cursor.fetchall()
print("\nTotal interview sessions:", len(sessions))
for s in sessions:
    print("Session ID:", s[0], "Role:", s[1], "Difficulty:", s[2], "Overall Score:", s[3])
    print("Strengths:", repr(s[4]))
    print("=" * 40)

conn.close()
