import json
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
TEST_DIR = PROJECT_DIR / "test-jds"
MAIN_FILE = PROJECT_DIR / "main.py"

TEST_FILES = [
    "01-backend-intern.txt",
    "02-messy-linkedin.txt",
    "03-incomplete-description.txt",
    "04-senior-role-with-salary.txt",
    "05-not-a-job-description.txt",
]

INVALID_JD_ERROR = "Provided input is not a valid job description."

REQUIRED_FIELDS = {
    "title",
    "company",
    "location",
    "remote_policy",
    "employment_type",
    "seniority",
    "min_years_experience",
    "required_skills",
    "nice_to_have_skills",
    "salary",
    "responsibilities",
}


def extract_json(output: str) -> dict | None:
    """Extract the final job JSON or invalid-input error from CLI output."""
    decoder = json.JSONDecoder()
    candidates = []

    for index, char in enumerate(output):
        if char != "{":
            continue

        try:
            data, _ = decoder.raw_decode(output[index:])
        except json.JSONDecodeError:
            continue

        if not isinstance(data, dict):
            continue

        # Prefer the invalid-input error response.
        if data.get("error") == INVALID_JD_ERROR:
            return data

        # Only accept objects containing the expected job fields.
        if REQUIRED_FIELDS.issubset(data.keys()):
            candidates.append(data)

    # Return the last matching job object, if one exists.
    return candidates[-1] if candidates else None


def run_test(filename: str) -> bool:
    file_path = TEST_DIR / filename

    print(f"\n{'=' * 60}")
    print(f"TEST: {filename}")
    print("=" * 60)

    if not file_path.is_file():
        print(f"FAIL: Test file not found: {file_path}")
        return False

    try:
        result = subprocess.run(
            [sys.executable, str(MAIN_FILE), str(file_path)],
            capture_output=True,
            text=True,
            cwd=PROJECT_DIR,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        print("FAIL: Test timed out after 120 seconds.")
        return False

    if result.stdout:
        print(result.stdout)

    if result.stderr:
        print("STDERR:")
        print(result.stderr)

    if result.returncode != 0:
        print(f"FAIL: Process exited with code {result.returncode}")
        return False

    data = extract_json(result.stdout)

    if data is None:
        print("FAIL: Could not find valid JSON in the output.")
        return False

    # Test the expected rejection response.
    if filename == "05-not-a-job-description.txt":
        if data.get("error") == INVALID_JD_ERROR:
            print("PASS: Invalid job description rejected.")
            return True

        print(f"FAIL: Unexpected response: {data}")
        return False

    # Validate the expected fields for regular job descriptions.
    missing_fields = REQUIRED_FIELDS - data.keys()

    if missing_fields:
        print(f"FAIL: Missing fields: {sorted(missing_fields)}")
        return False

    if "error" in data:
        print(f"FAIL: Valid job description was rejected: {data['error']}")
        return False

    # Basic type checks.
    if not isinstance(data["required_skills"], list):
        print("FAIL: required_skills must be a list.")
        return False

    if not isinstance(data["nice_to_have_skills"], list):
        print("FAIL: nice_to_have_skills must be a list.")
        return False

    if not isinstance(data["responsibilities"], list):
        print("FAIL: responsibilities must be a list.")
        return False

    if len(data["responsibilities"]) > 5:
        print("FAIL: More than five responsibilities returned.")
        return False

    print("PASS: JSON structure and basic types are valid.")
    return True


def main() -> None:
    if not MAIN_FILE.is_file():
        print(f"Error: main.py not found at {MAIN_FILE}")
        sys.exit(1)

    results = []

    for filename in TEST_FILES:
        passed = run_test(filename)
        results.append((filename, passed))

    print(f"\n{'=' * 60}")
    print("TEST SUMMARY")
    print("=" * 60)

    for filename, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{status}: {filename}")

    passed_count = sum(passed for _, passed in results)
    total_count = len(results)

    print(f"\nResult: {passed_count}/{total_count} tests passed.")

    if passed_count != total_count:
        sys.exit(1)


if __name__ == "__main__":
    main()