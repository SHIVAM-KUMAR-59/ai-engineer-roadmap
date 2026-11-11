import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "snapshots"

Record = dict[str, Any]
Dataset = dict[str, Any]
Manifest = dict[str, Any]

EXPORT_FILES = {
    "users": "users.jsonl",
    "categories": "categories.jsonl",
    "expenses": "expenses.jsonl",
    "recurring_truth": "recurring_truth.jsonl",
}


def serialize(value: object) -> str:
    if isinstance(value, (date, datetime)):
        return value.isoformat()

    raise TypeError(f"Cannot serialize {type(value).__name__}")


def write_jsonl(path: Path, records: list[Record]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            line = json.dumps(
                record,
                default=serialize,
                sort_keys=True,
                ensure_ascii=False,
            )
            file.write(line + "\n")


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(
            data,
            default=serialize,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def calculate_sha256(path: Path) -> str:
    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def write_traps_markdown(path: Path, traps: list[Record]) -> None:
    lines = [
        "# Spendwise Adversarial Traps",
        "",
        f"Total traps: {len(traps)}",
        "",
    ]

    for index, trap in enumerate(traps, start=1):
        lines.extend(
            [
                f"## {index}. {trap['id']}",
                "",
                trap.get("description", "No description provided."),
                "",
            ]
        )

        for key, value in trap.items():
            if key not in {"id", "description"}:
                lines.append(f"- **{key}:** `{value}`")

        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def export_dataset(
    dataset: Dataset,
    traps: list[Record],
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> Manifest:
    output_dir.mkdir(parents=True, exist_ok=True)

    # Export JSONL snapshots.
    for key, filename in EXPORT_FILES.items():
        write_jsonl(output_dir / filename, dataset[key])

    # Export trap metadata and documentation.
    write_json(output_dir / "traps.json", traps)
    write_traps_markdown(output_dir / "traps.md", traps)

    # Calculate hashes for all exported data files.
    exported_files = [
        *EXPORT_FILES.values(),
        "traps.json",
        "traps.md",
    ]

    hashes = {
        filename: calculate_sha256(output_dir / filename) for filename in exported_files
    }

    # Build manifest.
    manifest: Manifest = {
        "seed": dataset["seed"],
        "start_date": dataset["start_date"],
        "end_date": dataset["end_date"],
        "row_counts": {key: len(dataset[key]) for key in EXPORT_FILES},
        "trap_count": len(traps),
        "sha256": hashes,
    }

    write_json(output_dir / "manifest.json", manifest)

    return manifest
