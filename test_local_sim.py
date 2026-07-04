import os
import sys

# Ensure project root is in path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from backend.database import init_db, SessionLocal, InterviewSession, InterviewQuestion
from frontend.app import local_start_session, local_submit_answer, local_finish_session, local_get_session_details

def test():
    print("Initializing Database...")
    init_db()
    
    print("Starting session...")
    role = "API Development"
    difficulty = "Junior"
    is_timed = True
    time_limit = 150 # custom time limit
    
    session_id, questions = local_start_session(role, difficulty, is_timed, time_limit)
    print(f"Created session: {session_id}")
    print("Questions:")
    for q in questions:
        print(f"  - {q['question_id']}: {q['question_text']} (Limit: {q['time_limit']})")
        
    print("\nSubmitting answer for first question...")
    q1 = questions[0]
    user_ans = "GET retrieves data and is idempotent. POST creates data and is not idempotent. GET parameters are in URL, POST sends in body. GET is cacheable."
    
    try:
        eval_result = local_submit_answer(session_id, q1['question_id'], user_ans, 45)
        print("Evaluation result:")
        print(f"  Score: {eval_result['score']}")
        print(f"  Accuracy: {eval_result['accuracy']}")
        print(f"  Feedback: {eval_result['feedback'][:200]}...")
    except Exception as e:
        print("Error submitting answer:", e)
        import traceback
        traceback.print_exc()
        return

    print("\nFinishing session...")
    try:
        report = local_finish_session(session_id)
        print("Session report:")
        print(f"  Overall Score: {report['overall_score']}")
        print(f"  Strengths: {report['strengths']}")
    except Exception as e:
        print("Error finishing session:", e)
        import traceback
        traceback.print_exc()
        return
        
    print("\nGetting session details...")
    try:
        details = local_get_session_details(session_id)
        print("Session Details:")
        print(f"  Overall Score: {details['overall_score']}")
        for q in details['questions']:
            print(f"    Question {q['question_id']}:")
            print(f"      Answer: {repr(q['user_answer'])}")
            print(f"      Score: {q['score']}")
    except Exception as e:
        print("Error getting session details:", e)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test()
