# Default criteria configuration for Grades 1 to 5

DEFAULT_CRITERIA = {
    1: {
        "title": "Grade 1 Math Exam",
        "total_score": 100,
        "total_questions": 20,
        "domains": {
            "Counting & Cardinality": {
                "easy": {"count": 4, "points": 3},
                "medium": {"count": 2, "points": 5},
                "hard": {"count": 0, "points": 0}
            },
            "Addition & Subtraction (within 20)": {
                "easy": {"count": 3, "points": 4},
                "medium": {"count": 4, "points": 5},
                "hard": {"count": 2, "points": 8}
            },
            "Geometry (Basic Shapes)": {
                "easy": {"count": 3, "points": 4},
                "medium": {"count": 2, "points": 9},
                "hard": {"count": 0, "points": 0}
            }
        }
    },
    2: {
        "title": "Grade 2 Math Exam",
        "total_score": 100,
        "total_questions": 20,
        "domains": {
            "Double-digit Addition & Subtraction": {
                "easy": {"count": 3, "points": 4},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 2, "points": 6}
            },
            "Place Value (up to 1,000)": {
                "easy": {"count": 3, "points": 4},
                "medium": {"count": 2, "points": 6},
                "hard": {"count": 1, "points": 7}
            },
            "Measurement (Time & Money)": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 2, "points": 6},
                "hard": {"count": 2, "points": 5}
            }
        }
    },
    3: {
        "title": "Grade 3 Math Exam",
        "total_score": 100,
        "total_questions": 20,
        "domains": {
            "Multiplication & Division": {
                "easy": {"count": 3, "points": 3},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 2, "points": 7}
            },
            "Introduction to Fractions": {
                "easy": {"count": 2, "points": 3},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 1, "points": 9}
            },
            "Measurement (Area & Perimeter)": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 2, "points": 5},
                "hard": {"count": 2, "points": 7}
            }
        }
    },
    4: {
        "title": "Grade 4 Math Exam",
        "total_score": 100,
        "total_questions": 20,
        "domains": {
            "Multi-digit Arithmetic": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 1, "points": 7}
            },
            "Fractions (equivalence, operations)": {
                "easy": {"count": 3, "points": 4},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 2, "points": 7}
            },
            "Geometry (Angles & Lines)": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 2, "points": 5},
                "hard": {"count": 2, "points": 5.5} # We'll store points as floats or ints
            }
        }
    },
    5: {
        "title": "Grade 5 Math Exam",
        "total_score": 100,
        "total_questions": 20,
        "domains": {
            "Decimals and Fractions": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 2, "points": 7}
            },
            "Multi-digit Division": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 2, "points": 6},
                "hard": {"count": 2, "points": 7}
            },
            "Geometry (Volume & Coordinate Planes)": {
                "easy": {"count": 2, "points": 4},
                "medium": {"count": 3, "points": 5},
                "hard": {"count": 2, "points": 3}
            }
        }
    }
}

# Adjust hard points in Grade 4 Geometry to be integers (5 and 6) to keep score as int
DEFAULT_CRITERIA[4]["domains"]["Geometry (Angles & Lines)"]["hard"] = {"count": 2, "points": 5.5}

def get_criteria(grade: int) -> dict:
    """Gets default criteria config for a grade (1 to 5)."""
    return DEFAULT_CRITERIA.get(grade, {})

def get_criteria_summary(grade: int) -> str:
    """Returns a beautiful Markdown table summarizing the criteria for a grade."""
    config = get_criteria(grade)
    if not config:
        return f"No configuration found for Grade {grade}."
    
    summary = []
    summary.append(f"### Default Criteria Matrix for Grade {grade}")
    summary.append(f"**Exam Title:** {config['title']}")
    summary.append(f"**Target Questions:** {config['total_questions']} | **Target Score:** {config['total_score']} points")
    summary.append("")
    summary.append("| Domain | Difficulty | Questions | Score per Question | Subtotal |")
    summary.append("| :--- | :--- | :---: | :---: | :---: |")
    
    for domain, diffs in config["domains"].items():
        first = True
        for diff, d_cfg in diffs.items():
            count = d_cfg["count"]
            points = d_cfg["points"]
            if count == 0:
                continue
            
            # Format float points nicely
            pts_str = f"{points:.1f}" if isinstance(points, float) and not points.is_integer() else f"{int(points)}"
            subtotal_str = f"{count * points:.1f}" if isinstance(points, float) and not (count * points).is_integer() else f"{int(count * points)}"
            
            domain_cell = domain if first else ""
            summary.append(f"| {domain_cell} | {diff.capitalize()} | {count} | {pts_str} pts | {subtotal_str} pts |")
            first = False
            
    summary.append(f"| **Total** | | **{config['total_questions']}** | | **{config['total_score']} pts** |")
    return "\n".join(summary)

def validate_exam_against_criteria(grade: int, questions: list) -> list:
    """Validates if a list of questions matches the configured criteria for the grade.
    
    Returns:
        List of validation error strings. Empty list if validation passes perfectly.
    """
    config = get_criteria(grade)
    if not config:
        return [f"Grade {grade} is invalid. Supported grades are 1 to 5."]
    
    errors = []
    
    # Check total questions count
    actual_count = len(questions)
    expected_count = config["total_questions"]
    if actual_count != expected_count:
        errors.append(f"Question count mismatch: Found {actual_count} questions, expected exactly {expected_count}.")
        
    # Check total score sum
    actual_score = sum(q.get("score", 0) for q in questions)
    expected_score = config["total_score"]
    if actual_score != expected_score:
        errors.append(f"Total score mismatch: Sum of question scores is {actual_score} pts, expected exactly {expected_score} pts.")
        
    # Check distribution across domains and difficulties
    distribution = {} # (domain, difficulty) -> count
    for q in questions:
        # Standardize strings
        domain = q.get("domain", "").strip()
        diff = q.get("difficulty", "").strip().lower()
        key = (domain, diff)
        distribution[key] = distribution.get(key, 0) + 1
        
    # Compare with expected distribution
    for domain, diffs in config["domains"].items():
        for diff, d_cfg in diffs.items():
            expected = d_cfg["count"]
            # Try to match domain name flexibly (case-insensitive or substring)
            actual = 0
            for (act_domain, act_diff), act_count in distribution.items():
                if act_diff == diff and (act_domain.lower() in domain.lower() or domain.lower() in act_domain.lower()):
                    actual += act_count
            
            if actual != expected:
                errors.append(f"Distribution mismatch in '{domain}' ({diff}): Found {actual} questions, expected {expected}.")
                
    return errors
