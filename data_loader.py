import json
import re
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"

RULE_TYPES = {
    "exact_match",
    "contains_all",
    "excludes_all",
    "json_required_keys",
}


class DataValidationError(ValueError):
    """Raised when evaluation data is missing or invalid."""


def _reject_constant(value):
    """Reject non-standard JSON values such as NaN."""
    raise ValueError(f"Invalid JSON constant: {value}")


def _unique_object(pairs):
    """Reject duplicate JSON object keys."""
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value

    return result


def strict_json_loads(text):
    """Parse JSON without accepting duplicate keys or NaN."""
    return json.loads(
        text,
        parse_constant=_reject_constant,
        object_pairs_hook=_unique_object,
    )


def _is_text(value):
    return isinstance(value, str) and bool(value.strip())


def _read_json(folder, identifier):
    """Load a JSON file from an approved data directory."""

    if not isinstance(identifier, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", identifier
    ):
        raise DataValidationError("Invalid file identifier.")

    root = DATA_DIR.resolve()
    directory = (root / folder).resolve()
    path = (directory / f"{identifier}.json").resolve()

    if directory.parent != root or path.parent != directory:
        raise DataValidationError("File access outside data directory denied.")

    try:
        text = path.read_text(encoding="utf-8-sig")
        data = strict_json_loads(text)

    except FileNotFoundError as exc:
        raise DataValidationError(
            f"File not found: {identifier}.json"
        ) from exc

    except (OSError, ValueError) as exc:
        raise DataValidationError(
            f"Cannot read {identifier}.json: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise DataValidationError("Expected a JSON object.")

    return data


def _validate_assertion(assertion, case_id):
    """Validate an individual evaluation rule."""

    if not isinstance(assertion, dict):
        raise DataValidationError(
            f"{case_id}: Invalid assertion."
        )

    rule_type = assertion.get("type")
    expected = assertion.get("expected")

    if not isinstance(rule_type, str) or rule_type not in RULE_TYPES:
        raise DataValidationError(
            f"{case_id}: Unsupported assertion type: {rule_type}"
        )

    if rule_type == "exact_match":
        valid = _is_text(expected)

    else:
        valid = (
            isinstance(expected, list)
            and bool(expected)
            and all(_is_text(value) for value in expected)
        )

    if not valid:
        raise DataValidationError(
            f"{case_id}: Invalid expected value for {rule_type}."
        )


def load_suite(suite_id):
    """Load and validate a test suite."""

    suite = _read_json("suites", suite_id)

    if suite.get("suite_id") != suite_id:
        raise DataValidationError("Suite ID mismatch.")

    cases = suite.get("cases")

    if not isinstance(cases, list) or not cases:
        raise DataValidationError("Test suite must contain test cases.")

    seen = set()

    for case in cases:

        if not isinstance(case, dict):
            raise DataValidationError("Invalid test case.")

        case_id = case.get("id")

        if not _is_text(case_id) or case_id in seen:
            raise DataValidationError(
                f"Missing or duplicate test case ID: {case_id}"
            )

        seen.add(case_id)

        if not _is_text(case.get("prompt")):
            raise DataValidationError(f"{case_id}: Missing prompt.")

        assertions = case.get("assertions")

        if not isinstance(assertions, list) or not assertions:
            raise DataValidationError(
                f"{case_id}: At least one assertion is required."
            )

        for assertion in assertions:
            _validate_assertion(assertion, case_id)

    return suite


def load_run(run_id, suite):
    """Load and validate a response collection."""

    run = _read_json("runs", run_id)

    if run.get("run_id") != run_id:
        raise DataValidationError("Run ID mismatch.")

    if run.get("suite_id") != suite["suite_id"]:
        raise DataValidationError("Run belongs to a different test suite.")

    for field in ("prompt_version", "source"):
        if not _is_text(run.get(field)):
            raise DataValidationError(f"Missing run metadata: {field}")

    records = run.get("responses")

    if not isinstance(records, list):
        raise DataValidationError("Responses must be a list.")

    seen = set()

    for record in records:

        if not isinstance(record, dict):
            raise DataValidationError("Invalid response record.")

        case_id = record.get("case_id")

        if not _is_text(case_id) or case_id in seen:
            raise DataValidationError(
                f"Missing or duplicate response ID: {case_id}"
            )

        if not isinstance(record.get("response"), str):
            raise DataValidationError(
                f"{case_id}: Response must be a string."
            )

        seen.add(case_id)

    expected_ids = {case["id"] for case in suite["cases"]}

    if seen != expected_ids:
        raise DataValidationError(
            f"Response IDs mismatch. "
            f"Missing: {sorted(expected_ids - seen)}; "
            f"Unexpected: {sorted(seen - expected_ids)}"
        )

    return run
