import pyomo.environ as pyo


def optimize_assignments(students: list[dict], opportunities: list[dict]) -> dict:
    """Compute a recommendation-only integer assignment. It never persists assignments."""
    model = pyo.ConcreteModel()
    pairs = [
        (student["id"], opportunity["id"])
        for student in students
        for opportunity in opportunities
        if student["id"] in opportunity.get("eligible_student_ids", [student["id"]])
    ]
    model.pairs = pyo.Set(dimen=2, initialize=pairs)
    model.x = pyo.Var(model.pairs, domain=pyo.Binary)

    score_lookup = {
        (student["id"], opportunity["id"]): opportunity["scores"].get(str(student["id"]), 0)
        for student in students
        for opportunity in opportunities
    }
    model.objective = pyo.Objective(
        expr=sum(score_lookup[pair] * model.x[pair] for pair in model.pairs),
        sense=pyo.maximize,
    )

    student_ids = {student["id"] for student in students}
    opportunity_ids = {opportunity["id"] for opportunity in opportunities}

    model.student_limit = pyo.Constraint(
        student_ids,
        rule=lambda m, student_id: sum(
            m.x[pair] for pair in m.pairs if pair[0] == student_id
        ) <= 1,
    )
    model.vacancy_limit = pyo.Constraint(
        opportunity_ids,
        rule=lambda m, opportunity_id: sum(
            m.x[pair] for pair in m.pairs if pair[1] == opportunity_id
        ) <= next(
            opportunity["vacancies"]
            for opportunity in opportunities
            if opportunity["id"] == opportunity_id
        ),
    )

    solver = pyo.SolverFactory("appsi_highs")
    if not solver.available(False):
        solver = pyo.SolverFactory("highs")
    if not solver.available(False):
        return {
            "status": "SOLVER_UNAVAILABLE",
            "message": "HiGHS no está disponible en el entorno.",
            "assignments": [],
        }

    result = solver.solve(model)
    status = str(result.solver.termination_condition)
    assignments = []
    if status == "optimal":
        for pair in model.pairs:
            if pyo.value(model.x[pair]) >= 0.99:
                assignments.append({"student_id": pair[0], "opportunity_id": pair[1],
                                    "score": score_lookup[pair]})
    return {
        "status": status,
        "objective": pyo.value(model.objective) if status == "optimal" else None,
        "assignments": assignments,
        "recommendation_only": True,
    }
