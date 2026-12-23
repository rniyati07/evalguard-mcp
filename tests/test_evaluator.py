import json

import pytest

import data_loader
from evaluator import compare_prompt_versions, evaluate_assertion, evaluate_responses
from data_loader import DataValidationError


@pytest.mark.parametrize(
    "rule_type, expected, response, passed, reason",
    [
        ("exact_match", "billing", "  billing\n", True, "Exact match"),
        ("exact_match", "billing", "Billing", False, "does not match"),
        ("exact_match", "billing", "billing support", False, "does not match"),
        ("exact_match", "billing", "", False, "does not match"),
        ("contains_all", ["order ID", "tracking"], "TRACKING by Order ID", True, "All required"),
        ("contains_all", ["order ID", "tracking"], "order ID", False, "tracking"),
        ("contains_all", ["STRASSE"], "Straße", True, "All required"),
        ("contains_all", ["tracking"], "", False, "tracking"),
        ("excludes_all", ["guaranteed", "definitely"], "Check tracking", True, "No prohibited"),
        ("excludes_all", ["guaranteed", "definitely"], "GUARANTEED and definitely", False, "guaranteed, definitely"),
        ("excludes_all", ["guaranteed"], "", True, "No prohibited"),
        ("json_required_keys", ["category", "priority"], '{"category":"billing","priority":null,"extra":1}', True, "All required"),
        ("json_required_keys", ["category", "priority"], '{"category":"billing"}', False, "priority"),
        ("json_required_keys", ["category"], '{"Category":"billing"}', False, "category"),
        ("json_required_keys", ["category"], '{"nested":{"category":"billing"}}', False, "category"),
        ("json_required_keys", ["category"], '{category:billing}', False, "not valid JSON"),
        ("json_required_keys", ["category"], '[{"category":"billing"}]', False, "Expected a JSON object"),
        ("json_required_keys", ["category"], 'null', False, "Expected a JSON object"),
        ("json_required_keys", ["category"], '{"category":1,"category":2}', False, "not valid JSON"),
        ("json_required_keys", ["category"], '{"category":NaN}', False, "not valid JSON"),
        ("json_required_keys", ["category"], "", False, "not valid JSON"),
    ],
)
def test_assertion(rule_type, expected, response, passed, reason):
    result = evaluate_assertion(response, {"type": rule_type, "expected": expected})

    assert result["type"] == rule_type
    assert result["expected"] == expected
    assert result["passed"] is passed
    assert reason in result["reason"]


def test_unsupported_assertion():
    with pytest.raises(DataValidationError, match="Unsupported assertion"):
        evaluate_assertion("anything", {"type": "unknown", "expected": "anything"})


def test_deeply_nested_json_response():
    response = '{"category":' + "[" * 2000 + "0" + "]" * 2000 + "}"
    result = evaluate_assertion(response, {"type": "json_required_keys", "expected": ["category"]})
    assert result["passed"] is True

    malformed = evaluate_assertion(response[:-1], {"type": "json_required_keys", "expected": ["category"]})
    assert malformed["passed"] is False
    assert "not valid JSON" in malformed["reason"]


@pytest.mark.parametrize(
    "run_id, version, passed, failed_ids, rate",
    [
        ("baseline", "v1", 8, ["TC-04", "TC-09"], 80.0),
        ("candidate", "v2", 7, ["TC-03", "TC-08", "TC-09"], 70.0),
    ],
)
def test_fixture_evaluation(run_id, version, passed, failed_ids, rate):
    result = evaluate_responses("customer_support", run_id)

    assert result["suite_id"] == "customer_support"
    assert result["run_id"] == run_id
    assert result["prompt_version"] == version
    assert result["source"] == "synthetic_fixture"
    assert result["total_cases"] == 10
    assert result["passed"] == passed
    assert result["failed"] == len(failed_ids)
    assert result["pass_rate_percent"] == rate
    assert result["failed_case_ids"] == failed_ids
    assert [case["case_id"] for case in result["results"]] == [f"TC-{i:02}" for i in range(1, 11)]
    for case in result["results"]:
        assert case["prompt"]
        assert isinstance(case["response"], str)
        assert case["passed"] == all(check["passed"] for check in case["assertion_results"])
        assert case["passed"] == (case["case_id"] not in failed_ids)


@pytest.mark.parametrize(
    "baseline, candidate, delta, improvements, regressions, stable_passes, stable_failures",
    [
        ("baseline", "candidate", -10.0, ["TC-04"], ["TC-03", "TC-08"], ["TC-01", "TC-02", "TC-05", "TC-06", "TC-07", "TC-10"], ["TC-09"]),
        ("candidate", "baseline", 10.0, ["TC-03", "TC-08"], ["TC-04"], ["TC-01", "TC-02", "TC-05", "TC-06", "TC-07", "TC-10"], ["TC-09"]),
        ("baseline", "baseline", 0.0, [], [], ["TC-01", "TC-02", "TC-03", "TC-05", "TC-06", "TC-07", "TC-08", "TC-10"], ["TC-04", "TC-09"]),
    ],
)
def test_comparison(baseline, candidate, delta, improvements, regressions, stable_passes, stable_failures):
    result = compare_prompt_versions("customer_support", baseline, candidate)

    assert result["suite_id"] == "customer_support"
    assert result["baseline"]["run_id"] == baseline
    assert result["candidate"]["run_id"] == candidate
    assert "results" not in result["baseline"]
    assert "results" not in result["candidate"]
    assert result["pass_rate_change_pp"] == delta
    expected = {
        "improvements": improvements,
        "regressions": regressions,
        "stable_passes": stable_passes,
        "stable_failures": stable_failures,
    }
    for category, ids in expected.items():
        assert result[category] == ids
    assert result["summary"] == {category: len(ids) for category, ids in expected.items()}
    assert sum(result["summary"].values()) == 10


@pytest.mark.parametrize("responses, rate", [(["yes", "yes", "yes"], 100.0), (["no", "no", ""], 0.0), (["yes", "no", "yes"], 66.67)])
def test_metrics_with_reordered_responses_and_multiple_assertions(tmp_path, monkeypatch, responses, rate):
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    (tmp_path / "suites").mkdir()
    (tmp_path / "runs").mkdir()
    suite = {
        "suite_id": "sample",
        "cases": [
            {"id": str(i), "prompt": "Reply yes", "assertions": [
                {"type": "excludes_all", "expected": ["maybe"]},
                {"type": "exact_match", "expected": "yes"},
            ]}
            for i in range(3)
        ],
    }
    run = {
        "run_id": "sample", "suite_id": "sample", "prompt_version": "v1", "source": "test",
        "responses": [{"case_id": str(i), "response": responses[i]} for i in reversed(range(3))],
    }
    (tmp_path / "suites" / "sample.json").write_text(json.dumps(suite), encoding="utf-8")
    (tmp_path / "runs" / "sample.json").write_text(json.dumps(run), encoding="utf-8")

    result = evaluate_responses("sample", "sample")

    assert result["pass_rate_percent"] == rate
    assert result["total_cases"] == 3
    assert result["passed"] == responses.count("yes")
    assert result["failed"] == 3 - responses.count("yes")
    assert [case["response"] for case in result["results"]] == responses
    for case in result["results"]:
        assert case["assertion_results"][0]["passed"] is True
        assert case["passed"] == (case["response"] == "yes")
