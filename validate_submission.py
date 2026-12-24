import json
from dataclasses import asdict
from pathlib import Path

from harness.run_eval import load_snapshots, load_submission


PROJECT_ROOT = Path(__file__).resolve().parent


def main():
    snapshots = load_snapshots(PROJECT_ROOT / "snapshots")
    system = load_submission(PROJECT_ROOT / "submission")

    for snapshot in snapshots:
        system.ingest(snapshot)

    pages_by_snapshot = {
        snapshot.snapshot_id: {
            page.url: page.markdown
            for page in snapshot.pages
        }
        for snapshot in snapshots
    }

    conflicts = system.conflicts()

    assert conflicts, "Expected the detected conflicts."

    for conflict in conflicts:
        assert conflict.topic
        assert conflict.reason
        assert len(set(conflict.values)) >= 2
        assert len(conflict.sources) >= 2

        assert (
            conflict.resolution is None
            or conflict.resolution in conflict.values
        ), f"Resolution isn't among the values: {conflict.topic}"

        for source in conflict.sources:
            assert source.snapshot_id in pages_by_snapshot, (
                f"Unknown source snapshot: {source.snapshot_id}"
            )

            pages = pages_by_snapshot[source.snapshot_id]

            assert source.url in pages, (
                f"Source URL absent from snapshot: {source.url}"
            )

            assert source.quote, (
                f"Missing supporting quote: {conflict.topic}"
            )

            assert source.quote in pages[source.url], (
                f"Quote absent from source page: {conflict.topic}"
            )

    first_report = [asdict(item) for item in conflicts]
    second_report = [
        asdict(item) for item in system.conflicts()
    ]

    assert first_report == second_report, (
        "Repeated conflict reports differ."
    )

    before_first_snapshot = system.answer(
        "What is the APR for a 60-month auto loan "
        "on a 2025 vehicle?",
        as_of="2026-01-01",
    )

    assert before_first_snapshot.confident is False
    assert not before_first_snapshot.sources

    unsupported_term = system.answer(
        "What is the APR for a 73-month personal loan?"
    )

    assert unsupported_term.confident is False

    output = PROJECT_ROOT / "results/final-review"
    output.mkdir(parents=True, exist_ok=True)

    (output / "conflicts.json").write_text(
        json.dumps(first_report, indent=2),
        encoding="utf-8",
    )

    print("PASS: conflict structure and source quotations.")
    print("PASS: deterministic conflict report.")
    print("PASS: unavailable historical snapshot handling.")
    print("PASS: unsupported personal-loan term handling.")
    print("Reported conflicts:", len(conflicts))
    print("Report saved to results/final-review/conflicts.json")


if __name__ == "__main__":
    main()