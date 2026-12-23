import json

import pytest

import data_loader
from data_loader import DataValidationError, load_run, load_suite, strict_json_loads


@pytest.fixture
def data_files(tmp_path, monkeypatch):
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path)
    (tmp_path / "suites").mkdir()
    (tmp_path / "runs").mkdir()
    suite = {
        "suite_id": "sample",
        "cases": [{"id": "A", "prompt": "Reply yes", "assertions": [{"type": "exact_match", "expected": "yes"}]}],
    }
    run = {
        "run_id": "sample", "suite_id": "sample", "prompt_version": "v1", "source": "test",
        "responses": [{"case_id": "A", "response": "yes"}],
    }
    return tmp_path, suite, run


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def test_valid_suite_and_run(data_files):
    root, suite, run = data_files
    write_json(root / "suites" / "sample.json", suite)
    write_json(root / "runs" / "sample.json", run)
    assert load_suite("sample") == suite
    assert load_run("sample", suite) == run


def test_utf8_bom_and_blank_response(data_files):
    root, suite, run = data_files
    run["responses"][0]["response"] = ""
    (root / "runs" / "sample.json").write_text(json.dumps(run), encoding="utf-8-sig")
    assert load_run("sample", suite) == run


@pytest.mark.parametrize("identifier", ["../sample", "..\\sample", "sample.json", "/sample", "C:\\sample", "", "with space", None, 123])
def test_invalid_identifier(data_files, identifier):
    with pytest.raises(DataValidationError, match="Invalid file identifier"):
        load_suite(identifier)
    with pytest.raises(DataValidationError, match="Invalid file identifier"):
        load_run(identifier, data_files[1])


def test_missing_files(data_files):
    with pytest.raises(DataValidationError, match="File not found: missing.json"):
        load_suite("missing")
    with pytest.raises(DataValidationError, match="File not found: missing.json"):
        load_run("missing", data_files[1])


@pytest.mark.parametrize("content", [b"{", b'{"suite_id":"sample","suite_id":"sample"}', b'{"value":NaN}', b'{"value":Infinity}', b'\xff', b"[" * 2000 + b"0" + b"]" * 1999])
def test_invalid_json_file(data_files, content):
    root, suite, _ = data_files
    (root / "suites" / "sample.json").write_bytes(content)
    (root / "runs" / "sample.json").write_bytes(content)
    with pytest.raises(DataValidationError, match="Cannot read sample.json"):
        load_suite("sample")
    with pytest.raises(DataValidationError, match="Cannot read sample.json"):
        load_run("sample", suite)


@pytest.mark.parametrize("content", [[], None, "text", 42])
def test_json_root_must_be_object(data_files, content):
    root, suite, _ = data_files
    write_json(root / "suites" / "sample.json", content)
    write_json(root / "runs" / "sample.json", content)
    with pytest.raises(DataValidationError, match="Expected a JSON object"):
        load_suite("sample")
    with pytest.raises(DataValidationError, match="Expected a JSON object"):
        load_run("sample", suite)


def test_strict_json_parser():
    assert strict_json_loads('{"a": [true, null, 1], "nested": {"a": 2}}') == {"a": [True, None, 1], "nested": {"a": 2}}
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        strict_json_loads('{"nested":{"a":1,"a":2}}')


@pytest.mark.parametrize("cases", [[], None, {}, "text"])
def test_suite_requires_cases(data_files, cases):
    root, suite, _ = data_files
    suite["cases"] = cases
    write_json(root / "suites" / "sample.json", suite)
    with pytest.raises(DataValidationError, match="must contain test cases"):
        load_suite("sample")


def test_suite_id_mismatch(data_files):
    root, suite, _ = data_files
    suite["suite_id"] = "other"
    write_json(root / "suites" / "sample.json", suite)
    with pytest.raises(DataValidationError, match="Suite ID mismatch"):
        load_suite("sample")


@pytest.mark.parametrize(
    "case, message",
    [
        (None, "Invalid test case"),
        ({"id": " ", "prompt": "yes"}, "Missing or duplicate test case ID"),
        ({"id": [], "prompt": "yes"}, "Missing or duplicate test case ID"),
        ({"id": "B", "prompt": " "}, "Missing prompt"),
        ({"id": "B", "prompt": "yes", "assertions": []}, "At least one assertion"),
        ({"id": "B", "prompt": "yes", "assertions": {}}, "At least one assertion"),
    ],
)
def test_invalid_case(data_files, case, message):
    root, suite, _ = data_files
    suite["cases"].append(case)
    write_json(root / "suites" / "sample.json", suite)
    with pytest.raises(DataValidationError, match=message):
        load_suite("sample")


def test_duplicate_case_id(data_files):
    root, suite, _ = data_files
    suite["cases"].append(suite["cases"][0])
    write_json(root / "suites" / "sample.json", suite)
    with pytest.raises(DataValidationError, match="duplicate test case ID"):
        load_suite("sample")


@pytest.mark.parametrize(
    "assertion, message",
    [
        (None, "Invalid assertion"),
        ({"type": "unknown", "expected": "yes"}, "Unsupported assertion type"),
        ({"type": [], "expected": "yes"}, "Unsupported assertion type"),
        ({"type": "exact_match", "expected": " "}, "Invalid expected value"),
        ({"type": "exact_match", "expected": ["yes"]}, "Invalid expected value"),
        ({"type": "contains_all", "expected": "yes"}, "Invalid expected value"),
        ({"type": "excludes_all", "expected": []}, "Invalid expected value"),
        ({"type": "json_required_keys", "expected": ["key", 1]}, "Invalid expected value"),
        ({"type": "contains_all", "expected": [" "]}, "Invalid expected value"),
    ],
)
def test_invalid_assertion(data_files, assertion, message):
    root, suite, _ = data_files
    suite["cases"][0]["assertions"] = [assertion]
    write_json(root / "suites" / "sample.json", suite)
    with pytest.raises(DataValidationError, match=message):
        load_suite("sample")


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("run_id", "other", "Run ID mismatch"),
        ("suite_id", "other", "different test suite"),
        ("prompt_version", "", "Missing run metadata: prompt_version"),
        ("source", None, "Missing run metadata: source"),
        ("responses", {}, "Responses must be a list"),
        ("responses", [None], "Invalid response record"),
        ("responses", [{"case_id": "", "response": "yes"}], "Missing or duplicate response ID"),
        ("responses", [{"case_id": "A", "response": 1}], "Response must be a string"),
        ("responses", [{"case_id": "A", "response": "yes"}, {"case_id": "A", "response": "no"}], "duplicate response ID"),
        ("responses", [], "Missing: \\['A'\\]"),
        ("responses", [{"case_id": "B", "response": "yes"}], "Unexpected: \\['B'\\]"),
    ],
)
def test_invalid_run(data_files, field, value, message):
    root, suite, run = data_files
    run[field] = value
    write_json(root / "runs" / "sample.json", run)
    with pytest.raises(DataValidationError, match=message):
        load_run("sample", suite)
