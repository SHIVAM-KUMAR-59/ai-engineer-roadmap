
from eval.data.generator import build_dataset
from eval.data.traps import inject_traps
from eval.data.exporter import export_dataset


def main():
    base_dataset = build_dataset(seed=1337)
    dataset, traps = inject_traps(base_dataset)

    manifest = export_dataset(dataset, traps)

    print("Dataset generation complete.")
    print(f"Base expenses: {len(base_dataset['expenses'])}")
    print(f"Final expenses: {len(dataset['expenses'])}")
    print(f"Trap count: {len(traps)}")
    print(f"Exported rows: {manifest['row_counts']}")
    print("Output: data/snapshots/")


if __name__ == "__main__":
    main()
