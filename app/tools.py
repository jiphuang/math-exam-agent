import json
from google.adk.tools import ToolContext
from app import database
from app import criteria

def get_default_criteria_summary(grade: int) -> dict:
    """Gets a detailed Markdown summary of the default exam criteria matrix for a grade (1 to 5).
    
    Args:
        grade: Integer representing the grade level (1 to 5).
        
    Returns:
        A dictionary with 'status' and 'summary' keys.
    """
    if grade < 1 or grade > 5:
        return {
            "status": "error",
            "message": f"Invalid grade {grade}. Only Grades 1 to 5 are supported."
        }
        
    summary = criteria.get_criteria_summary(grade)
    return {
        "status": "success",
        "grade": grade,
        "summary": summary
    }

def search_approved_exams(grade: int) -> dict:
    """Searches the database for previously approved exams for a specific grade level.
    
    Args:
        grade: Integer representing the grade level (1 to 5).
        
    Returns:
        A dictionary containing the list of matching exams.
    """
    if grade < 1 or grade > 5:
        return {
            "status": "error",
            "message": f"Invalid grade {grade}. Only Grades 1 to 5 are supported."
        }
        
    exams = database.list_approved_exams(grade)
    return {
        "status": "success",
        "grade": grade,
        "exams": exams
    }

def load_approved_exam(exam_id: int) -> dict:
    """Loads a full approved exam (questions and answers) from the database by its exam ID.
    
    Args:
        exam_id: The unique integer ID of the exam to load.
        
    Returns:
        A dictionary containing the exam metadata and all questions.
    """
    exam = database.load_approved_exam(exam_id)
    if not exam:
        return {
            "status": "error",
            "message": f"Exam with ID {exam_id} not found."
        }
    return {
        "status": "success",
        "exam": exam
    }

def save_approved_exam(grade: int, exam_title: str, questions_json: str) -> dict:
    """Saves a generated and teacher-approved exam to the local database.
    
    Args:
        grade: Integer representing grade level (1 to 5).
        exam_title: A title for this exam (e.g. 'Grade 3 Fractions & Area Midterm').
        questions_json: A JSON string containing an array of question dicts. Each question dict
                        must have: 'domain', 'difficulty', 'question_text', 'answer', 'explanation', 'score'.
                        
    Returns:
        A dictionary indicating success or failure, and the saved exam ID if successful.
    """
    if grade < 1 or grade > 5:
        return {
            "status": "error",
            "message": f"Invalid grade {grade}. Only Grades 1 to 5 are supported."
        }
        
    try:
        questions = json.loads(questions_json)
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to parse questions_json. Must be a valid JSON list. Error: {str(e)}"
        }
        
    if not isinstance(questions, list):
        return {
            "status": "error",
            "message": "questions_json must contain a list of questions."
        }
        
    # Validate against criteria
    errors = criteria.validate_exam_against_criteria(grade, questions)
    if errors:
        # We still allow saving if the teacher explicitly wanted a custom override,
        # but we warn them. Or we can just log validation errors.
        # Let's perform a warning or pass it to save.
        pass
        
    try:
        total_score = sum(int(q.get("score", 0)) for q in questions)
        exam_id = database.save_approved_exam(grade, exam_title, total_score, questions)
        return {
            "status": "success",
            "message": f"Exam successfully saved to database as ID {exam_id}.",
            "exam_id": exam_id,
            "validation_warnings": errors
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Database save failed: {str(e)}"
        }
        
def get_session_overrides(tool_context: ToolContext) -> dict:
    """Gets any active session overrides for the criteria.
    
    Args:
        tool_context: Context containing session state.
    """
    return tool_context.state.get("criteria_overrides", {})

def save_session_override(grade: int, criteria_overrides_json: str, tool_context: ToolContext) -> dict:
    """Saves customized criteria overrides for the current session state.
    
    Args:
        grade: Integer grade level (1 to 5).
        criteria_overrides_json: A JSON string mapping domain names to custom counts/points.
                                 e.g., {"Introduction to Fractions": {"easy": {"count": 4, "points": 3}}}
        tool_context: Context containing session state.
    """
    try:
        overrides = json.loads(criteria_overrides_json)
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to parse overrides JSON. Error: {str(e)}"
        }
        
    tool_context.state["criteria_overrides"] = {
        "grade": grade,
        "overrides": overrides
    }
    
    return {
        "status": "success",
        "message": f"Session overrides saved for Grade {grade}."
    }
