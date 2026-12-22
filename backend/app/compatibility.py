def calculate_compatibility(student_gpa: float | None, required_gpa: float | None,
                           student_skills: set[str], required_skills: set[str]) -> dict:
    criteria = []
    skill_score = 0
    if required_skills:
        matched = student_skills & required_skills
        missing = required_skills - student_skills
        skill_score = round(len(matched) / len(required_skills) * 70)
        criteria.append({"name": "Competencias", "score": skill_score, "weight": 70,
                         "matched": sorted(matched), "missing": sorted(missing)})
    else:
        skill_score = 70
        criteria.append({"name": "Competencias", "score": 70, "weight": 70,
                         "matched": [], "missing": []})

    gpa_score = 30
    if required_gpa is not None:
        gpa_score = 30 if student_gpa is not None and student_gpa >= required_gpa else 0
    criteria.append({"name": "Promedio académico", "score": gpa_score, "weight": 30,
                     "matched": [] if gpa_score else ["No cumple el promedio mínimo"], "missing": []})
    total = min(100, skill_score + gpa_score)
    return {"total": total, "criteria": criteria,
            "meets_minimum": gpa_score == 30 if required_gpa is not None else True}
