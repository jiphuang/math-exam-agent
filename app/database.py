import sqlite3
import os
import json
from datetime import datetime

# Place database in the root folder of the math-exam-agent project
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "math_exams.db")

def init_db():
    """Initializes the SQLite database tables if they do not exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create exams table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        grade INTEGER NOT NULL,
        title TEXT NOT NULL,
        total_score INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Create exam_questions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS exam_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER NOT NULL,
        domain TEXT NOT NULL,
        difficulty TEXT NOT NULL,
        question_text TEXT NOT NULL,
        answer TEXT NOT NULL,
        explanation TEXT NOT NULL,
        score INTEGER NOT NULL,
        FOREIGN KEY(exam_id) REFERENCES exams(id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

def save_approved_exam(grade: int, title: str, total_score: int, questions: list) -> int:
    """Saves an approved exam and its questions to the database.
    
    Args:
        grade: Integer representing grade level (1 to 5).
        title: Title of the exam.
        total_score: Total sum score of all questions.
        questions: List of dictionaries, each representing a question.
                   Each question must contain keys: 'domain', 'difficulty', 'question_text', 'answer', 'explanation', 'score'.
    
    Returns:
        The inserted exam's ID.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Insert exam metadata
        cursor.execute(
            "INSERT INTO exams (grade, title, total_score) VALUES (?, ?, ?)",
            (grade, title, total_score)
        )
        exam_id = cursor.lastrowid
        
        # Insert each question
        for q in questions:
            cursor.execute("""
            INSERT INTO exam_questions (exam_id, domain, difficulty, question_text, answer, explanation, score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                exam_id,
                q.get("domain", ""),
                q.get("difficulty", ""),
                q.get("question_text", ""),
                q.get("answer", ""),
                q.get("explanation", ""),
                q.get("score", 0)
            ))
            
        conn.commit()
        return exam_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def list_approved_exams(grade: int) -> list:
    """Retrieves all approved exams for a specific grade.
    
    Returns:
        List of dictionaries containing exam summaries.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, grade, title, total_score, created_at FROM exams WHERE grade = ? ORDER BY id DESC", (grade,))
    rows = cursor.fetchall()
    
    exams = []
    for row in rows:
        exams.append({
            "id": row["id"],
            "grade": row["grade"],
            "title": row["title"],
            "total_score": row["total_score"],
            "created_at": row["created_at"]
        })
        
    conn.close()
    return exams

def load_approved_exam(exam_id: int) -> dict:
    """Loads a full exam (metadata + questions) by its ID.
    
    Returns:
        A dictionary with exam info and a list of questions, or None if not found.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get exam metadata
    cursor.execute("SELECT id, grade, title, total_score, created_at FROM exams WHERE id = ?", (exam_id,))
    exam_row = cursor.fetchone()
    
    if not exam_row:
        conn.close()
        return None
        
    exam = {
        "id": exam_row["id"],
        "grade": exam_row["grade"],
        "title": exam_row["title"],
        "total_score": exam_row["total_score"],
        "created_at": exam_row["created_at"],
        "questions": []
    }
    
    # Get exam questions
    cursor.execute("""
    SELECT id, domain, difficulty, question_text, answer, explanation, score 
    FROM exam_questions WHERE exam_id = ?
    """, (exam_id,))
    q_rows = cursor.fetchall()
    
    for q in q_rows:
        exam["questions"].append({
            "id": q["id"],
            "domain": q["domain"],
            "difficulty": q["difficulty"],
            "question_text": q["question_text"],
            "answer": q["answer"],
            "explanation": q["explanation"],
            "score": q["score"]
        })
        
    conn.close()
    return exam

# Run initialization on import
init_db()
