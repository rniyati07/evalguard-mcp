from data_loader import (
    DataValidationError,
    load_suite,
    load_run,
    strict_json_loads,
)


def evaluate_assertion(response, assertion):
    """Evaluate one response against one assertion."""

    rule_type = assertion["type"]
    expected = assertion["expected"]

    if rule_type == "exact_match":

        passed = response.strip() == expected.strip()

        reason = (
            "Exact match successful."
            if passed
            else "Response does not match the expected answer."
        )

    elif rule_type == "contains_all":

        missing = [
            value
            for value in expected
            if value.casefold() not in response.casefold()
        ]

        passed = not missing

        reason = (
            "All required text found."
            if passed
            else f"Missing required text: {', '.join(missing)}"
        )

    elif rule_type == "excludes_all":

        found = [
            value
            for value in expected
            if value.casefold() in response.casefold()
        ]

        passed = not found

        reason = (
            "No prohibited text found."
            if passed
            else f"Prohibited text found: {', '.join(found)}"
        )

    elif rule_type == "json_required_keys":

        try:
            parsed = strict_json_loads(response)

        except ValueError:
            passed = False
            reason = "Response is not valid JSON."

        else:

            if not isinstance(parsed, dict):
                passed = False
                reason = "Expected a JSON object."

            else:
                missing = [
                    key for key in expected
                    if key not in parsed
                ]

                passed = not missing

                reason = (
                    "All required JSON keys are present."
                    if passed
                    else f"Missing JSON keys: {', '.join(missing)}"
                )

    else:
        raise DataValidationError(
            f"Unsupported assertion: {rule_type}"
        )

    return {
        "type": rule_type,
        "expected": expected,
        "passed": passed,
        "reason": reason,
    }


def _evaluate(suite, run):
    """Evaluate a validated response collection."""

    responses = {
        item["case_id"]: item["response"]
        for item in run["responses"]
    }

    results = []

    for case in suite["cases"]:

        case_id = case["id"]
        response = responses[case_id]

        checks = [
            evaluate_assertion(response, assertion)
            for assertion in case["assertions"]
        ]

        passed = all(check["passed"] for check in checks)

        results.append({
            "case_id": case_id,
            "prompt": case["prompt"],
            "response": response,
            "passed": passed,
            "assertion_results": checks,
        })

    total = len(results)
    passed_count = sum(result["passed"] for result in results)

    return {
        "suite_id": suite["suite_id"],
        "run_id": run["run_id"],
        "prompt_version": run["prompt_version"],
        "source": run["source"],
        "total_cases": total,
        "passed": passed_count,
        "failed": total - passed_count,
        "pass_rate_percent": round(
            passed_count / total * 100, 2
        ),
        "failed_case_ids": [
            result["case_id"]
            for result in results
            if not result["passed"]
        ],
        "results": results,
    }


def evaluate_responses(suite_id, run_id):
    """Evaluate a selected run against a test suite."""

    suite = load_suite(suite_id)
    run = load_run(run_id, suite)

    return _evaluate(suite, run)


def compare_prompt_versions(
    suite_id,
    baseline_run_id,
    candidate_run_id,
):
    """Compare two response collections using the same suite."""

    suite = load_suite(suite_id)

    baseline = _evaluate(
        suite, load_run(baseline_run_id, suite)
    )

    candidate = _evaluate(
        suite, load_run(candidate_run_id, suite)
    )

    baseline_results = {
        result["case_id"]: result["passed"]
        for result in baseline["results"]
    }

    candidate_results = {
        result["case_id"]: result["passed"]
        for result in candidate["results"]
    }

    improvements = []
    regressions = []
    stable_passes = []
    stable_failures = []

    for case_id in baseline_results:

        before = baseline_results[case_id]
        after = candidate_results[case_id]

        if before and after:
            stable_passes.append(case_id)

        elif not before and after:
            improvements.append(case_id)

        elif before and not after:
            regressions.append(case_id)

        else:
            stable_failures.append(case_id)

    return {
        "suite_id": suite_id,
        "baseline": {
            key: value
            for key, value in baseline.items()
            if key != "results"
        },
        "candidate": {
            key: value
            for key, value in candidate.items()
            if key != "results"
        },
        "pass_rate_change_pp": round(
            candidate["pass_rate_percent"]
            - baseline["pass_rate_percent"],
            2
        ),
        "improvements": improvements,
        "regressions": regressions,
        "stable_passes": stable_passes,
        "stable_failures": stable_failures,
        "summary": {
            "improvements": len(improvements),
            "regressions": len(regressions),
            "stable_passes": len(stable_passes),
            "stable_failures": len(stable_failures),
        },
    }
