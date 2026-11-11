import hashlib
import json

from eval.data.exporter import export_dataset
from eval.data.generator import build_dataset
from eval.data.traps import inject_traps


def generate_dataset():
    base = build_dataset(seed=1337)
    return inject_traps(base)


def read_jsonl(path):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def test_export_creates_all_expected_files(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    expected_files = {
        "users.jsonl",
        "categories.jsonl",
        "expenses.jsonl",
        "recurring_truth.jsonl",
        "traps.json",
        "traps.md",
        "manifest.json",
    }

    actual_files = {path.name for path in tmp_path.iterdir()}

    assert actual_files == expected_files


def test_jsonl_row_counts_match_dataset(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    for key in (
        "users",
        "categories",
        "expenses",
        "recurring_truth",
    ):
        records = read_jsonl(tmp_path / f"{key}.jsonl")
        assert len(records) == len(dataset[key])


def test_jsonl_records_match_dataset(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    for key in (
        "users",
        "categories",
        "expenses",
        "recurring_truth",
    ):
        records = read_jsonl(tmp_path / f"{key}.jsonl")

        expected = [
            json.loads(
                json.dumps(
                    record,
                    default=lambda value: value.isoformat(),
                    sort_keys=True,
                )
            )
            for record in dataset[key]
        ]

        assert records == expected


def test_traps_json_matches_trap_metadata(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    exported_traps = json.loads((tmp_path / "traps.json").read_text(encoding="utf-8"))

    assert exported_traps == traps
    assert len(exported_traps) == 10


def test_manifest_contains_correct_metadata(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["seed"] == 1337
    assert manifest["start_date"] == "2026-05-01"
    assert manifest["end_date"] == "2026-10-31"
    assert manifest["trap_count"] == 10

    assert manifest["row_counts"] == {
        "users": 3,
        "categories": 33,
        "expenses": 682,
        "recurring_truth": 57,
    }


def test_manifest_hashes_match_exported_files(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))

    for filename, expected_hash in manifest["sha256"].items():
        actual_hash = hashlib.sha256((tmp_path / filename).read_bytes()).hexdigest()

        assert actual_hash == expected_hash


def test_repeated_exports_are_deterministic(tmp_path):
    dataset1, traps1 = generate_dataset()
    dataset2, traps2 = generate_dataset()

    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    export_dataset(dataset1, traps1, first_dir)
    export_dataset(dataset2, traps2, second_dir)

    filenames = {
        "users.jsonl",
        "categories.jsonl",
        "expenses.jsonl",
        "recurring_truth.jsonl",
        "traps.json",
        "traps.md",
        "manifest.json",
    }

    for filename in filenames:
        first_content = (first_dir / filename).read_bytes()
        second_content = (second_dir / filename).read_bytes()

        assert first_content == second_content


def test_traps_markdown_contains_all_trap_names(tmp_path):
    dataset, traps = generate_dataset()

    export_dataset(dataset, traps, tmp_path)

    content = (tmp_path / "traps.md").read_text(encoding="utf-8")

    for trap in traps:
        assert trap["id"] in content
