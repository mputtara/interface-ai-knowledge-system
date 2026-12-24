from pathlib import Path

from harness.run_eval import Page, Snapshot, load_submission
from dataclasses import replace
from harness.run_eval import (
    Page,
    Snapshot,
    load_snapshots,
    load_submission,
)

PROJECT_ROOT = Path(__file__).resolve().parent
import re
from decimal import Decimal, InvalidOperation

def make_snapshot(first_rate, second_rate):
    urls = [
        "https://www.dupaco.com/personal/loans/auto-loans/",
        "https://www.dupaco.com/personal/loans/auto-motorcycle-loans",
    ]

    pages = [
        Page(
            url=url,
            title="Review fixture",
            markdown=(
                "| 2024-27 Model Year | 60 Months | "
                f"{rate} APR |"
            ),
            fetched_at="2026-09-28",
        )
        for url, rate in zip(
            urls,
            [first_rate, second_rate],
        )
    ]

    return Snapshot(
        snapshot_id="review-product-pages",
        taken_on="2026-09-28",
        pages=pages,
    )


def main():
    system = load_submission(PROJECT_ROOT / "submission")

    disagreements = system.find_auto_conflicts(
        make_snapshot("5.39%", "5.49%")
    )

    assert len(disagreements) == 1
    assert disagreements[0].resolution is None
    assert set(disagreements[0].values) == {
        "5.39%", "5.49%"
    }

    agreements = system.find_auto_conflicts(
        make_snapshot("5.39%", "5.39%")
    )

    assert agreements == []

    print("PASS: disagreeing product pages remain unresolved.")
    print("PASS: agreeing product pages create no conflict.")
    snapshots = load_snapshots(PROJECT_ROOT / "snapshots")
    latest = snapshots[-1]

    product_page = next(
        page
        for page in latest.pages
        if page.url.rstrip("/").endswith(
            "/personal/checking-accounts"
        )
    )

    offer_page = next(
        page
        for page in latest.pages
        if page.url.rstrip("/").endswith("/checking-offer-lp")
    )

    account_names = {
        record["account"]
        for record in system.extract_deposit_rates(
            product_page.markdown
        )
    }

    offer_rates = system.extract_checking_offer_rates(
        offer_page.markdown,
        account_names,
    )

    print("\nCHECKING-OFFER RATE EVIDENCE")

    for record in offer_rates:
        print(
            record["account"],
            record["balance_tier"],
            record["apy"],
            record["effective_on"],
        )

    checking_conflicts = (
        system.find_checking_offer_conflicts(latest)
    )

    print("\nCHECKING APY CONFLICTS")

    for conflict in checking_conflicts:
        print("Topic:", conflict.topic)
        print("Values:", conflict.values)
        print("Resolution:", conflict.resolution)
        print("Reason:", conflict.reason)

        for source in conflict.sources:
            print("Source:", source.url)

    mortgage_paths = [
        "/personal/loans/home-loans",
        "/homebuying-guidance",
    ]

    print("\nMORTGAGE TABLE EVIDENCE")

    for path in mortgage_paths:
        page = next(
            page
            for page in latest.pages
            if page.url.rstrip("/").endswith(path)
        )

        records = system.extract_mortgage_rates(
            page.markdown
        )

        print("\nSource:", page.url)

        for record in records:
            if not record["program"].startswith("Purchase:"):
                continue

            effective_on = system.effective_date_for_row(
                page.markdown,
                record["quote"],
            )

            print(
                record["program"],
                "| Rate:", record["rate"],
                "| APR:", record["apr"],
                "| Points:", record["points"],
                "| Effective:", effective_on,
            )

    mortgage_conflicts = system.find_mortgage_conflicts(latest)

    print("\nMORTGAGE APR CONFLICTS:", len(mortgage_conflicts))

    for conflict in mortgage_conflicts:
        print("\nTopic:", conflict.topic)
        print("Values:", conflict.values)
        print("Resolution:", conflict.resolution)
        print("Reason:", conflict.reason)

    certificate_paths = (
        "/personal/savings-account",
        "/personal/savings/holiday-club-account",
        "/rates",
    )

    certificate_evidence = {}

    for page in latest.pages:
        if not page.url.rstrip("/").endswith(
            certificate_paths
        ):
            continue

        for record in system.extract_certificate_rates(
            page.markdown
        ):
            # Keep the full name: don't remove Roth,
            # Traditional, jumbo, or special qualifiers.
            name = re.sub(
                r"\s+",
                " ",
                record["name"].lower()
                .replace("–", "-")
                .replace("—", "-"),
            ).strip()

            minimum = record["min_to_earn"]
            minimum = minimum.replace("$", "").replace(",", "")

            try:
                minimum = Decimal(minimum)
            except InvalidOperation:
                continue

            key = (name, minimum)

            certificate_evidence.setdefault(
                key, []
            ).append({
                **record,
                "url": page.url,
            })

    print("\nCERTIFICATE APY COMPARISONS")

    for (name, minimum), records in sorted(
        certificate_evidence.items()
    ):
        urls = {record["url"] for record in records}

        if len(urls) < 2:
            continue

        apys = {
            Decimal(record["apy"].rstrip("%"))
            for record in records
        }

        print(
            name,
            "| Minimum:", minimum,
            "| Sources:", len(urls),
            "| APYs:", sorted(apys),
            "|", "AGREE" if len(apys) == 1 else "REVIEW",
        )
    personal_page = next(
        page
        for page in latest.pages
        if page.url.rstrip("/").endswith(
            "/personal/credit-cards"
        )
    )

    central_page = next(
        page
        for page in latest.pages
        if page.url.rstrip("/").endswith("/rates")
    )

    product_cards = system.extract_personal_card_rates(
        personal_page.markdown
    )

    central_cards = system.extract_card_rate_tables(
        central_page.markdown,
        card_names={
            record["card"] for record in product_cards
        },
        customer_type="personal",
    )

    print("\nCENTRAL CREDIT-CARD RATE EVIDENCE")

    for record in central_cards:
        print(
            record["card"],
            "| Type:", record["rate_type"],
            "| APR:", record["apr_min"],
            "to", record["apr_max"],
        )
    card_conflicts = system.find_card_conflicts(latest)

    assert card_conflicts == []
    print("PASS: matching standard card ranges create no conflict.")

    # Change one central-table quote in memory only.
    platinum = next(
        record
        for record in central_cards
        if record["card"] == "Platinum Visa"
        and record["rate_type"] == "standard"
    )

    original_quote = platinum["quote"]
    changed_quote = original_quote.replace(
        "12.50%",
        "13.50%",
        1,
    )

    assert changed_quote != original_quote

    changed_page = replace(
        central_page,
        markdown=central_page.markdown.replace(
            original_quote,
            changed_quote,
            1,
        ),
    )

    simulated_snapshot = Snapshot(
        snapshot_id="review-card-disagreement",
        taken_on=latest.taken_on,
        pages=[personal_page, changed_page],
    )

    simulated_conflicts = system.find_card_conflicts(
        simulated_snapshot
    )

    assert len(simulated_conflicts) == 1
    assert simulated_conflicts[0].resolution is None

    print("PASS: differing standard ranges remain unresolved.")
    
if __name__ == "__main__":
    main()