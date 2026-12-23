# Tool and dataset reference

## Tool 1 — `evaluate_responses`

**Display title:** Evaluate AI Responses

Evaluates one saved response collection against a test suite. Every assertion must pass for a case to pass.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `suite_id` | string | Yes | File ID in `data/suites/`, such as `customer_support` |
| `run_id` | string | Yes | File ID in `data/runs/`, such as `baseline` |

Example arguments:

```json
{"suite_id": "customer_support", "run_id": "candidate"}
```

### Output fields

| Field | Description |
|---|---|
| `suite_id`, `run_id` | IDs of the evaluated suite and run |
| `prompt_version`, `source` | Metadata from the response collection |
| `total_cases` | Number of cases in the suite |
| `passed`, `failed` | Number of passing and failing cases |
| `pass_rate_percent` | `passed / total_cases × 100`, rounded to two decimal places |
| `failed_case_ids` | IDs of failing cases, in suite order |
| `results` | Detailed case results in suite order |

Each case result contains `case_id`, `prompt`, `response`, `passed` and `assertion_results`. Each assertion result contains `type`, `expected`, `passed` and `reason`.

For candidate case TC-03 the failed assertion is:

```json
{
  "type": "contains_all",
  "expected": ["5 business days", "original payment method"],
  "passed": false,
  "reason": "Missing required text: 5 business days"
}
```

## Tool 2 — `compare_prompt_versions`

**Display title:** Compare Prompt Versions

Evaluates two saved response collections using the same suite and compares each case's pass/fail status.

| Parameter | Type | Required | Description |
|---|---|---|---|
| `suite_id` | string | Yes | Common suite file ID |
| `baseline_run_id` | string | Yes | Earlier or reference response collection |
| `candidate_run_id` | string | Yes | Modified response collection |

Example arguments:

```json
{
  "suite_id": "customer_support",
  "baseline_run_id": "baseline",
  "candidate_run_id": "candidate"
}
```

### Output fields

| Field | Description |
|---|---|
| `suite_id` | Common suite ID |
| `baseline`, `candidate` | Evaluation summaries containing the metrics and failed IDs for each run, excluding detailed `results` |
| `pass_rate_change_pp` | Candidate pass rate minus baseline pass rate, in percentage points, rounded to two decimal places |
| `improvements` | Cases failing in baseline and passing in candidate |
| `regressions` | Cases passing in baseline and failing in candidate |
| `stable_passes` | Cases passing in both runs |
| `stable_failures` | Cases failing in both runs |
| `summary` | Counts for each of the four transition categories |

Each case belongs to one category. Reversing the run IDs reverses improvements and regressions and changes the sign of the pass-rate difference. Comparing a run with itself produces a zero difference and only stable outcomes.

### Demonstrated transition details

| Case | Baseline | Candidate | Explanation |
|---|---|---|---|
| TC-03 | Pass | Fail | Candidate omits the five-business-day refund timeline. |
| TC-04 | Fail | Pass | Candidate includes both the unused-product and 30-day return conditions. |
| TC-08 | Pass | Fail | Candidate omits the before-dispatch cancellation condition. |
| TC-09 | Fail | Fail | Baseline has malformed JSON. Candidate has valid JSON but lacks `priority`. |

## Assertion types

| Type | Expected value | Pass condition |
|---|---|---|
| `exact_match` | Nonblank string | Response equals the expected string after trimming surrounding whitespace, using case-sensitive comparison. |
| `contains_all` | Nonempty list of nonblank strings | Response contains every expected substring using case-insensitive Unicode matching. |
| `excludes_all` | Nonempty list of nonblank strings | Response contains none of the prohibited substrings, using case-insensitive Unicode matching. |
| `json_required_keys` | Nonempty list of nonblank strings | Response parses as a JSON object and contains every specified top-level key, using case-sensitive key lookup. |

The JSON rule allows extra keys and checks presence even when a value is `null`. It does not validate a key's value type. Duplicate JSON keys and nonstandard constants such as `NaN` and `Infinity` are rejected. Empty responses are allowed in the run data and evaluated under the same rules.

## Data format

To create additional data, place a suite file in `data/suites/` and a response collection file in `data/runs/`. The filename stem must match the ID in the file. IDs used to load files can contain ASCII letters, digits, underscores and hyphens.

Example suite file `data/suites/example.json`:

```json
{
  "suite_id": "example",
  "description": "Sample classification suite",
  "cases": [
    {
      "id": "TC-01",
      "prompt": "Classify a refund question.",
      "assertions": [{"type": "exact_match", "expected": "billing"}]
    }
  ]
}
```

Example response file `data/runs/example_run.json`:

```json
{
  "run_id": "example_run",
  "suite_id": "example",
  "prompt_version": "v1",
  "source": "synthetic_fixture",
  "prompt_template": "Classify customer support questions.",
  "responses": [{"case_id": "TC-01", "response": "billing"}]
}
```

The loader requires a nonempty cases list, unique case IDs, nonblank prompts, and at least one valid assertion per case. A run requires matching `suite_id`, nonblank `prompt_version` and `source`, and one string response per suite case with no duplicate, missing or extra case IDs. Response ordering is independent of suite ordering. The description and prompt template are optional descriptive fields.

For real outputs, collect model responses separately, save the exact response text and provide accurate `source` metadata. Use a shared suite ID and test case set for both collections.

## Errors and annotations

Both tools are marked read-only (`read_only_hint=True`) and closed-world (`open_world_hint=False`). They use local data and do not modify it. Missing files, invalid IDs, malformed JSON and invalid data produce descriptive tool errors. Incorrect types or missing required tool arguments are handled by the SDK. Callers can retry valid requests on the same connection. See [troubleshooting](troubleshooting.md).
