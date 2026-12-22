from app.compatibility import calculate_compatibility
from app.optimization import optimize_assignments


def test_compatibility_returns_explained_score():
    result = calculate_compatibility(
        student_gpa=16,
        required_gpa=14,
        student_skills={"python", "sql"},
        required_skills={"python", "sql", "power bi"},
    )
    assert result["total"] == 77
    assert result["meets_minimum"] is True
    assert result["criteria"][0]["matched"] == ["python", "sql"]
    assert "power bi" in result["criteria"][0]["missing"]


def test_required_gpa_is_not_ignored():
    result = calculate_compatibility(10, 14, {"python"}, {"python"})
    assert result["total"] == 70
    assert result["meets_minimum"] is False


def test_hiGHS_assignment_is_optimal():
    result = optimize_assignments(
        [{"id": 1}, {"id": 2}],
        [
            {"id": 10, "vacancies": 1, "scores": {"1": 90, "2": 70}, "eligible_student_ids": [1, 2]},
            {"id": 11, "vacancies": 1, "scores": {"1": 60, "2": 95}, "eligible_student_ids": [1, 2]},
        ],
    )
    assert result["status"] == "optimal"
    assert result["objective"] == 185
    assert len(result["assignments"]) == 2
