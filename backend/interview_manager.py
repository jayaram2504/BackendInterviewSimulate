# backend/interview_manager.py
import json
import os
import logging
import re
from langchain_core.prompts import ChatPromptTemplate
try:
    from backend.mock_data import evaluate_answer_offline
except ImportError:
    from mock_data import evaluate_answer_offline


logger = logging.getLogger(__name__)

# System prompt templates
EVALUATION_SYSTEM_PROMPT = """You are an expert Backend Developer Technical Interviewer.
Your task is to evaluate the candidate's answer to the given question based on the provided rubrics and knowledge context.
Return your evaluation ONLY as a valid JSON object. Do not include any markdown styling, formatting blocks, or surrounding text.

JSON Schema:
{{
  "score": (integer, 0 to 100 overall score),
  "accuracy": (integer, 0 to 100 for technical precision and completeness),
  "code_quality": (integer, 0 to 100 for syntax, structure, readability, or N/A as 100 if no code required),
  "optimization": (integer, 0 to 100 for efficiency, time/space complexity awareness, scale considerations),
  "communication": (integer, 0 to 100 for clarity, structure, terminology),
  "feedback": (string, Markdown bullet points containing:
                     - **Accuracy Feedback**: [evaluation of technical correctness/details]
                     - **Code Quality Feedback**: [evaluation of code patterns or N/A]
                     - **Optimization Feedback**: [evaluation of efficiency/scalability/complexity]
                     - **Communication Feedback**: [evaluation of articulation/clarity]),
  "rubric_assessment": {{
    "RubricTopic1": "Assessment detail...",
    "RubricTopic2": "Assessment detail..."
  }}
}}

Question: {question}
Role: {role}
Difficulty: {difficulty}
Reference Rubrics: {rubrics}
Reference Context: {context}

Candidate Answer: {answer}
"""

SUMMARY_SYSTEM_PROMPT = """You are an expert Backend Developer Technical Coach.
Analyze the candidate's technical interview transcript (questions and evaluated answers).
Provide an overall summary of their performance in JSON format.
Return ONLY a valid JSON object. Do not include markdown or external formatting.

JSON Schema:
{{
  "overall_score": (integer, 0 to 100, calculate the average or weighted performance),
  "strengths": (string, bullet-pointed list of key technical areas they mastered during the session),
  "weaknesses": (string, bullet-pointed list of topics they struggled with or missed),
  "recommendations": (string, bullet-pointed list of concrete topics, reference architectures, or programming exercises to study next)
}}

Interview Transcript:
{transcript}
"""

class InterviewManager:
    def __init__(self, rag_engine):
        self.rag_engine = rag_engine
        
    def evaluate_answer(self, question_id: str, question_text: str, role: str, difficulty: str, rubrics_dict: dict, user_answer: str, keywords_list: list = None) -> dict:
        """Evaluates a single question's answer using Gemini API or offline fallback."""
        if not user_answer or user_answer.strip() == "" or user_answer == "Candidate did not submit an answer or timed out.":
            return {
                "score": 0,
                "accuracy": 0,
                "code_quality": 0,
                "optimization": 0,
                "communication": 0,
                "feedback": "Candidate did not submit an answer or timed out.",
                "rubric_assessment": {k.capitalize(): "Not demonstrated (No answer submitted)" for k in rubrics_dict.keys()}
            }

        api_key = os.environ.get("GOOGLE_API_KEY", "")
        
        # 1. Retrieve RAG context
        context = self.rag_engine.retrieve_context(question_text)
        
        if not api_key:
            logger.info("No GOOGLE_API_KEY found. Using offline fallback evaluation.")
            eval_result = evaluate_answer_offline(question_id, user_answer, rubrics_dict, keywords_list)
            # Inject context reference if present in fallback
            if context and context != "No relevant knowledge base reference found.":
                eval_result["feedback"] += " [RAG reference was retrieved to guide evaluation.]"
            return eval_result

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Format rubrics as text
            rubrics_text = "\n".join([f"- {k}: {v}" for k, v in rubrics_dict.items()])
            
            # Create LangChain chain
            prompt = ChatPromptTemplate.from_template(EVALUATION_SYSTEM_PROMPT)
            model = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                google_api_key=api_key,
                temperature=0.2
            )
            
            chain = prompt | model
            response = chain.invoke({
                "question": question_text,
                "role": role,
                "difficulty": difficulty,
                "rubrics": rubrics_text,
                "context": context,
                "answer": user_answer
            })
            
            # Clean up output in case model returned markdown code block
            resp_content = response.content.strip()
            if resp_content.startswith("```"):
                # strip out markdown blocks
                resp_content = re.sub(r"^```json\s*", "", resp_content)
                resp_content = re.sub(r"^```\s*", "", resp_content)
                resp_content = re.sub(r"\s*```$", "", resp_content)
            
            eval_data = json.loads(resp_content)
            return eval_data
            
        except Exception as e:
            logger.error(f"Failed to evaluate answer using LLM: {e}. Falling back to offline evaluation.")
            return evaluate_answer_offline(question_id, user_answer, rubrics_dict, keywords_list)

    def generate_interview_report(self, role: str, difficulty: str, question_records: list) -> dict:
        """Generates a final summary report of the interview session."""
        api_key = os.environ.get("GOOGLE_API_KEY", "")
        
        if not api_key:
            logger.info("No GOOGLE_API_KEY found. Generating offline summary report.")
            return self._generate_report_offline(role, difficulty, question_records)
            
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Build transcript text for the prompt
            transcript_items = []
            for idx, q in enumerate(question_records):
                transcript_items.append(
                    f"Question {idx+1}: {q.question_text}\n"
                    f"Candidate's Answer: {q.user_answer}\n"
                    f"Scores - Accuracy: {q.accuracy}, Code Quality: {q.code_quality}, Optimization: {q.optimization}, Comm: {q.communication}\n"
                    f"Feedback: {q.feedback}\n"
                )
            transcript_text = "\n---\n".join(transcript_items)
            
            prompt = ChatPromptTemplate.from_template(SUMMARY_SYSTEM_PROMPT)
            model = ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                google_api_key=api_key,
                temperature=0.3
            )
            
            chain = prompt | model
            response = chain.invoke({"transcript": transcript_text})
            
            resp_content = response.content.strip()
            if resp_content.startswith("```"):
                import re
                resp_content = re.sub(r"^```json\s*", "", resp_content)
                resp_content = re.sub(r"^```\s*", "", resp_content)
                resp_content = re.sub(r"\s*```$", "", resp_content)
                
            report_data = json.loads(resp_content)
            return report_data
            
        except Exception as e:
            logger.error(f"Failed to generate report using LLM: {e}. Generating offline report.")
            return self._generate_report_offline(role, difficulty, question_records)

    def _generate_report_offline(self, role: str, difficulty: str, question_records: list) -> dict:
        """Generates a fallback report based on raw question scores and basic heuristics."""
        if not question_records:
            return {
                "overall_score": 0,
                "strengths": "- No questions answered.",
                "weaknesses": "- No questions answered.",
                "recommendations": "- Start a new interview and answer the questions."
            }
            
        # Safely compute averages using only graded questions
        graded_qs = [q for q in question_records if q.score is not None]
        if not graded_qs:
            graded_qs = question_records
            
        scores = [q.score for q in graded_qs if q.score is not None]
        avg_score = sum(scores) / len(scores) if scores else 50
        
        avg_accuracy = sum(q.accuracy for q in graded_qs if q.accuracy is not None) / len(graded_qs)
        avg_code = sum(q.code_quality for q in graded_qs if q.code_quality is not None) / len(graded_qs)
        avg_opt = sum(q.optimization for q in graded_qs if q.optimization is not None) / len(graded_qs)
        avg_comm = sum(q.communication for q in graded_qs if q.communication is not None) / len(graded_qs)
        
        strengths = []
        weaknesses = []
        recommendations = []
        
        # Accuracy feedback
        if avg_accuracy >= 80:
            strengths.append("High Conceptual Accuracy: You demonstrated an excellent grasp of theoretical backend architectures, protocol guidelines, and design rules.")
        elif avg_accuracy >= 55:
            strengths.append("Decent Basic Precision: You correctly identified the primary design components and avoided major conceptual blunders.")
        else:
            weaknesses.append("Significant Precision Gaps: Your responses missed several key technical specifications and correct definitions.")
            
        # Code Quality feedback
        if avg_code >= 80:
            strengths.append("Solid Code Architecture: Your answers featured well-structured code snippets, precise SQL joins, or syntactic correctness.")
        elif avg_code >= 55:
            strengths.append("Understandable Logic Flow: You displayed a clear understanding of programming patterns and logical execution steps.")
        else:
            weaknesses.append("Lack of Concrete Implementation: Your responses omitted syntax blocks or contained severe logical/syntactic flaws.")
            
        # Optimization feedback
        if avg_opt >= 75:
            strengths.append("Proactive Performance Focus: You systematically analyzed algorithmic complexity, caching layouts, and database indexing optimizations.")
        elif avg_opt >= 55:
            strengths.append("Awareness of Bottlenecks: You correctly acknowledged basic scalability and memory management concerns.")
        else:
            weaknesses.append("Neglected Scalability Constraints: You paid little attention to space/time complexity bounds, memory footprints, or system constraints.")
            
        # Communication feedback
        if avg_comm >= 80:
            strengths.append("Excellent Technical Articulation: You structured your ideas clearly and used professional terminology appropriate for senior engineers.")
        elif avg_comm >= 55:
            strengths.append("Logical Explanation Flow: Your thought process was readable and generally straightforward to follow.")
        else:
            weaknesses.append("Overly Brief Explanations: Answers were too short, lacking logical elaboration or structured developer vocabulary.")
            
        # Actionable recommendations based on brackets
        if avg_accuracy < 80:
            recommendations.append(f"Deep dive into the official standards, specs, and documentation of tools specific to {role}.")
        if avg_code < 80:
            recommendations.append("Practice writing compilable code snippets on paper or in a simple text editor to build muscle memory for language structures.")
        if avg_opt < 75:
            recommendations.append("Analyze time/space complexity (Big-O) of your solutions, and study design patterns for high-throughput scaling.")
        if avg_comm < 80:
            recommendations.append("Use technical answer structuring methods like the STAR framework to present comprehensive engineering designs clearly.")
            
        # Role-based custom suggestions
        if role == "API Development":
            recommendations.append("Study REST API principles, idempotency of methods, standard status code uses, and rate limiting algorithms like Token Bucket or Sliding Windows.")
        elif role == "DBMS & SQL":
            recommendations.append("Review detailed SQL query execution plans (using EXPLAIN), index structures like B-Trees and Hash indexes, transaction isolation levels, and Normalization forms.")
        elif role == "System Design":
            recommendations.append("Analyze distributed system architectures including load balancers, caching tiers, message brokers (Kafka/RabbitMQ), and database partitioning schemas.")
        elif role == "Python & Backend":
            recommendations.append("Deepen your understanding of Python memory management, reference counting vs generational GC, the GIL limits, and asynchronous models (asyncio).")
            
        # Format lists as strings
        strengths_str = "\n".join([f"- {s}" for s in strengths]) if strengths else "- Demonstrated basic concepts."
        weaknesses_str = "\n".join([f"- {w}" for w in weaknesses]) if weaknesses else "- No major weaknesses identified."
        recommendations_str = "\n".join([f"- {r}" for r in recommendations])
        
        return {
            "overall_score": int(avg_score),
            "strengths": strengths_str,
            "weaknesses": weaknesses_str,
            "recommendations": recommendations_str
        }

    def get_questions(self, role: str, difficulty: str, count: int = 5) -> list:
        """
        Retrieves a list of questions.
        If Gemini API key is configured and documents are indexed in RAG,
        generates new questions dynamically from RAG context.
        Otherwise, falls back to static questions.
        """
        api_key = os.environ.get("GOOGLE_API_KEY", "")
        
        # Check if RAG has indexed documents
        has_documents = False
        if self.rag_engine.use_vector_db and self.rag_engine.vector_store:
            has_documents = True
        elif self.rag_engine.local_retriever and self.rag_engine.local_retriever.documents:
            has_documents = True
            
        if api_key and has_documents:
            try:
                logger.info("RAG documents and Gemini key detected. Generating dynamic questions...")
                return self.generate_questions_from_rag(role, difficulty, count)
            except Exception as e:
                logger.error(f"Dynamic RAG question generation failed: {e}. Falling back to static pool.")
                
        logger.info("Using static questions (RAG not initialized or offline).")
        from backend.mock_data import get_questions_for_interview
        return get_questions_for_interview(role, difficulty, count)

    def generate_questions_from_rag(self, role: str, difficulty: str, count: int = 5) -> list:
        """Generates dynamic interview questions using Gemini based on retrieved RAG context."""
        from langchain_google_genai import ChatGoogleGenerativeAI
        
        # Query RAG with keywords related to role to get relevant context
        query = f"Technical concepts, patterns, tools, and interview questions about {role} for a {difficulty} level developer"
        context = self.rag_engine.retrieve_context(query, top_k=6)
        
        if not context or context == "No relevant knowledge base reference found.":
            raise ValueError("No RAG context available for question generation.")
            
        prompt_template = """You are an expert Backend Developer Technical Interviewer.
Your task is to generate exactly {count} technical interview questions for a candidate interviewing for the role of "{role}" at the "{difficulty}" experience level.
You MUST base these questions on the provided RAG Reference Context. The questions must challenge the candidate on the concepts, tools, or architectures mentioned in the context.

For each question, define:
1. A unique ID (e.g., "rag_{role_abbr}_{difficulty_abbr}_1", where role_abbr is a short abbreviation like api, db, sys, py, and difficulty_abbr is jr, mid, sr).
2. The question text (clear, challenging, and directly asking about the concepts in the context).
3. A set of detailed rubrics for evaluation (e.g. accuracy, security, performance, structure, code quality) with specific criteria.
4. A list of 6-10 keywords to check in the candidate's response.
5. The default time limit in seconds (integer, typically between 120 and 300 depending on complexity).

Return your response ONLY as a valid JSON object matching the schema below. Do not include markdown code block styling or any surrounding text.

JSON Schema:
{{
  "questions": [
    {{
      "id": "string",
      "question": "string",
      "time_limit": integer,
      "rubrics": {{
        "rubric_name_1": "criteria...",
        "rubric_name_2": "criteria..."
      }},
      "keywords": ["keyword1", "keyword2", ...]
    }},
    ...
  ]
}}

RAG Reference Context:
{context}
"""
        
        # Format abbreviations for question IDs
        role_abbr = "api"
        if "db" in role.lower():
            role_abbr = "db"
        elif "system" in role.lower():
            role_abbr = "sys"
        elif "python" in role.lower():
            role_abbr = "py"
            
        diff_abbr = "jr"
        if "mid" in difficulty.lower():
            diff_abbr = "mid"
        elif "senior" in difficulty.lower():
            diff_abbr = "sr"

        prompt = ChatPromptTemplate.from_template(prompt_template)
        
        api_key = os.environ.get("GOOGLE_API_KEY", "")
        model = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=api_key,
            temperature=0.7
        )
        
        chain = prompt | model
        response = chain.invoke({
            "count": count,
            "role": role,
            "difficulty": difficulty,
            "role_abbr": role_abbr,
            "difficulty_abbr": diff_abbr,
            "context": context
        })
        
        resp_content = response.content.strip()
        if resp_content.startswith("```"):
            resp_content = re.sub(r"^```json\s*", "", resp_content)
            resp_content = re.sub(r"^```\s*", "", resp_content)
            resp_content = re.sub(r"\s*```$", "", resp_content)
            
        data = json.loads(resp_content)
        questions = data.get("questions", [])
        
        valid_questions = []
        for idx, q in enumerate(questions):
            if "id" in q and "question" in q and "rubrics" in q and "keywords" in q:
                # Ensure unique ids
                q["id"] = f"rag_{role_abbr}_{diff_abbr}_{idx+1}"
                if "time_limit" not in q or not isinstance(q["time_limit"], int):
                    q["time_limit"] = 120
                valid_questions.append(q)
                
        if not valid_questions:
            raise ValueError("No valid questions generated from RAG.")
            
        logger.info(f"Successfully generated {len(valid_questions)} questions from RAG context.")
        return valid_questions
