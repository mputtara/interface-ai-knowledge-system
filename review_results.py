import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
RESULTS_FOLDER = "student-routing-v1"

CATEGORIES = {
    "branch_info",
    "entity_attribution",
    "list_completeness",
    "tier_disambiguation",
}

def read_jsonl(path):
    return [
        json.loads(line)
        for line in path.read_text().splitlines()
        if line.strip()
    ]


def main():
    questions = read_jsonl(
        PROJECT_ROOT / "eval/public_eval.jsonl"
    )

    results = read_jsonl(
        PROJECT_ROOT
        / "results"
        / RESULTS_FOLDER
        / "per_question.jsonl"
    )

    results_by_id = {
        result["id"]: result
        for result in results
    }

    selected_questions = [
        item
        for item in questions
        if item["category"] in CATEGORIES
        and results_by_id.get(
            item["id"], {}
        ).get("score", 0) < 1.0
    ]

    print("Results folder:", RESULTS_FOLDER)
    print("Selected questions:", len(selected_questions))

    for item in selected_questions:
        result = results_by_id.get(item["id"])

        print("\n" + "=" * 60)
        print("ID:", item["id"])
        print("Category:", item["category"])
        print("Question:", item["question"])
        print("As of:", item.get("as_of"))
        print("Expected:", item["expected_answer"])
        print("Must include:", item.get("must_include", []))
        print("Must avoid:", item.get("must_not_include", []))

        if result is None:
            print("No saved result found.")
            continue

        answer = result["answer"]

        print("Score:", result["score"])
        print("Our answer:", answer["text"])
        print("Confident:", answer["confident"])

        for source in answer["sources"]:
            print("Source:", source["url"])

        print(
            "Expected sources:",
            item.get("expected_sources", []),
        )
        print("Missed:", result.get("missed", []))
        print("Source credit:", result.get("source_hit"))


if __name__ == "__main__":
    main()