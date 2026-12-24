# Interface AI Knowledge System

A Python implementation for answering questions from dated website
snapshots, preserving historical information and reporting supported
source disagreements.

## Requirements

- Python 3.11
- The original company-provided participant kit
- No third-party Python packages or API keys

## Local setup

Clone this repository, then copy these folders from the original
participant kit into the repository's top folder:

- `harness/`
- `eval/`
- `snapshots_zip/`

These supplied files are excluded from Git. The website data is
event-only and is not redistributed in this repository.

Create a Python 3.11 environment. For example, using uv:

```bash
uv venv --python 3.11 .venv
source .venv/bin/activate
```

The submission uses only the Python standard library and the supplied
harness contract.

## Evaluate

Run from the repository's top folder:

```bash
python harness/run_eval.py \
  --submission submission \
  --eval eval/public_eval.jsonl \
  --out results/public-evaluation
```

The scorer automatically extracts the supplied snapshot ZIPs.

The latest local public evaluation scored 0.9465 on 40 questions,
with zero errors and no stale-trap hits. This does not measure
hidden-question performance or separately grade conflict coverage.

## Additional checks

```bash
python validate_submission.py
python review_conflicts.py
```

The checks cover source quotations, deterministic conflict output,
historical availability, unsupported terms, and selected synthetic
conflict scenarios. They do not establish exhaustive correctness.

To inspect example answers:

```bash
python explore.py --filter mortgage
python explore.py --all
```

## Submission

The graded implementation and supporting documents are in:

- `submission/solution.py`
- `submission/requirements.txt`
- `submission/NOTES.md`

See `submission/NOTES.md` for resolution rules, supported topics,
validation details, and known limitations.

The organizers should evaluate with their original harness and data.