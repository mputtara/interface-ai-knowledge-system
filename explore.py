import argparse
from pathlib import Path

from harness.run_eval import load_snapshots, load_submission


PROJECT_ROOT = Path(__file__).resolve().parent

CHECKS = [
    (
        "What's the APR for a 60-month auto loan "
        "on a 2025 model-year vehicle?",
        None,
    ),
    (
        "What's the APR for a 60-month auto loan "
        "on a 2025 model-year vehicle?",
        "2026-06-15",
    ),
    (
        "What is the APY on the 17-month special certificate?",
        None,
    ),
    (
        "What was the rate on the 10-month jumbo special certificate?",
        "2026-05-31",
    ),
    (
        "What is your rate on a 7/1 adjustable-rate mortgage?",
        None,
    ),
    (
        "What is the address of the Galena Branch?",
        None,
    ),
    (
        "Provide current checking account interest rates.",
        None,
    ),
    (
        "Do any Share Savings tiers pay 0.35% APY?",
        None,
    ),
    (
        "Do any savings tiers pay 0.35% APY?",
        None,
    ),
    (
        "What is Dupaco's Home$tart program?",
        None,
    ),
    (
        "How can I update my contact information with Dupaco?",
        None,
    ),
    (
        "How do I change my mailing address?",
        None,
    ),
    (
        "How many branches does Dupaco have?",
        None,
    ),
    (
        "Is the Hy-Vee branch still open today (October 2026)?",
        None,
    ),
    (
        "When was the Hy-Vee branch scheduled to close?",
        None,
    ),
    (
        "Where can Hy-Vee branch members go for full-service banking?",
        None,
    ),
    (
        "How do I join Dupaco online?",
        None,
    ),
    (
        "Who is eligible to become a Dupaco member?",
        None,
    ),
    (
        "Can you tell me the interest rate for a 30-year mortgage?",
        None,
    ),
    (
        "What is the APR for a $250,000 "
        "30-year fixed refinance mortgage?",
        None,
    ),
    (
        "What recognition has Dupaco received from Forbes?",
        None,
    ),
    (
        "How many Dupaco employees used Volunteer Time Off in 2023?",
        None,
    ),
    (
        "How many employees used VTO in 2024?",
        None,
    ),
    (
        "How many Dupaco employees used Volunteer Time Off last year?",
        None,
    ),
    (
        "What credit cards do you offer and what are their APRs?",
        None,
    ),
    (
        "What are the business credit card rates?",
        None,
    ),
        (
        "What is the APR on a 36-month personal loan?",
        None,
    ),
    (
        "What is the rate on a 3-year personal loan?",
        None,
    ),
    (
        "What is the APR on a 72-month personal loan?",
        None,
    ),
        (
        "What dividend rate do I earn on Share Savings "
        "with a balance between $10,000 and $24,999?",
        None,
    ),
    (
        "What dividend rate do I earn on Share Savings "
        "with a balance between $9,000 and $15,000?",
        None,
    ),
    (
        "Compare Share Savings rates on $10,000 and $24,999.",
        None,
    ),
        (
        "What is Dupaco's routing number?",
        None,
    ),
        (
        "I'm a student going to a new university — "
        "do you have any loan options with flexibility?",
        None,
    ),
    (
        "What student loan refinancing options do you offer?",
        None,
    ),
        (
        "Can I add my Dupaco debit and credit cards to a mobile wallet?",
        None,
    ),
        (
        "What are the mortgage rates right now?",
        None,
    ),
        (
        "I am a student. What is the APR for a "
        "60-month auto loan on a 2025 vehicle?",
        None,
    ),
        (
        "Can I add my debit and credit cards to a mobile wallet?",
        None,
    ),
    (
        "What fees do I pay to use a mobile wallet?",
        None,
    ),
    (
        "Can I use my mobile wallet if my phone is lost?",
        None,
    ),
    (
        "Does the mobile wallet work offline?",
        None,
    ),
        (
        "What is the APR for a 30-year fixed "
        "refinance mortgage of $500,000",
        None,
    ),
    (
        "What is the APR for a 30-year fixed "
        "refinance mortgage of $500,000.",
        None,
    ),
    (
        "What is the APR for a 30-year fixed "
        "refinance mortgage of $500k?",
        None,
    ),
        (
        "Who can become a member?",
        None,
    ),
    (
        "Who qualifies for Dupaco membership?",
        None,
    ),
    (
        "Who is eligible to become a Dupaco member?",
        None,
    ),
        (
        "What is the APR on a Rewards Visa?",
        None,
    ),
    (
        "What is the APR on a Business Rewards Visa?",
        None,
    ),
    (
        "Compare the APRs on Platinum Visa and Business Rewards Visa.",
        None,
    ),
    (
        "What's the URL for Dupaco's branch and ATM locator?",
        None,
    ),
    (
        "What are your business checking account rates?",
        None,
    ),
]


def show_answer(system, question, as_of=None, details=False):
    answer = system.answer(question, as_of=as_of)

    print("\n" + "=" * 60)
    print("Question:", question)

    if as_of:
        print("As of:", as_of)

    print("Confident:", answer.confident)
    print(answer.text)

    if details and answer.conflict_note:
        print("Conflict note:", answer.conflict_note)

    for source in answer.sources:
        print("Source:", source.url)

        if details:
            print("Snapshot:", source.snapshot_id)

            if source.quote:
                print("Evidence:", source.quote)


def main():
    parser = argparse.ArgumentParser(
        description="Inspect example answers from the submission."
    )

    parser.add_argument(
        "--filter",
        default="credit card",
        help="Show questions containing this text.",
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Run every question in CHECKS.",
    )

    parser.add_argument(
        "--details",
        action="store_true",
        help="Also show evidence, snapshot IDs, and conflict notes.",
    )

    args = parser.parse_args()

    selected_checks = [
        (question, as_of)
        for question, as_of in CHECKS
        if args.all
        or args.filter.lower() in question.lower()
    ]

    if not selected_checks:
        print("No matching questions in CHECKS.")
        return

    snapshots = load_snapshots(PROJECT_ROOT / "snapshots")
    system = load_submission(PROJECT_ROOT / "submission")

    for snapshot in snapshots:
        system.ingest(snapshot)

    print(
        f"Loaded {len(snapshots)} snapshots; "
        f"running {len(selected_checks)} example questions."
    )

    for question, as_of in selected_checks:
        show_answer(
            system,
            question,
            as_of=as_of,
            details=args.details,
        )

    latest = snapshots[-1]

    personal_loan_page = next(
        page
        for page in latest.pages
        if page.url.rstrip("/").endswith(
            "/personal/loans/personal-loans"
        )
    )

    rates = system.extract_personal_loan_rates(
        personal_loan_page.markdown
    )

    print("\nPERSONAL LOAN APRS")

    for rate in rates:
        print(
            rate["term_months"],
            "months:",
            rate["apr"],
        )


if __name__ == "__main__":
    main()