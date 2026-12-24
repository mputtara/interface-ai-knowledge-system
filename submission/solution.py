"""
Starter solution — deliberately naive. It works, and it scores badly on purpose.

It keeps only the LATEST copy of each page and returns the paragraph that shares the most
words with the question. It never notices that pages disagree, ignores `as_of`, and
returns no conflicts. Your job is to do much better.

Keep the `build()` function and the three methods; change everything else.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(next(d / "harness" for d in Path(__file__).resolve().parents if (d / "harness" / "contract.py").exists())))
from contract import Answer, Conflict, Snapshot, Source  # noqa: E402
from decimal import Decimal
WORD = re.compile(r"[a-z0-9$%.]+")
from datetime import datetime

class NaiveKnowledge:
    def __init__(self):
        self.pages = {}
        self.snapshots = []
        self.branch_hours = {}

    def ingest(self, snapshot: Snapshot) -> None:
        self.snapshots.append(snapshot)

        hours_records = []

        for page in snapshot.pages:
            self.pages[page.url] = (
                snapshot.snapshot_id,
                page.markdown,
            )

            if "/newsroom/" not in page.url:
                continue

            record = self.extract_branch_hours(page)

            if not (record["lobby"] or record["drive_up"]):
                continue

            hours_records.append({
                **record,
                "snapshot_id": snapshot.snapshot_id,
                "snapshot_date": snapshot.taken_on,
                "source_type": "branch_announcement",
            })

        self.branch_hours[snapshot.snapshot_id] = hours_records

    def answer(self, question, as_of=None):
        selected = None

        for snapshot in self.snapshots:
            if as_of is not None and snapshot.taken_on > as_of:
                continue

            if selected is None or snapshot.taken_on > selected.taken_on:
                selected = snapshot

        if selected is None:
            return Answer(
                text="I don't have a snapshot available for that date.",
                confident=False,
            )       
        

        def mentions(pattern):
            return bool(re.search(
                pattern,
                question,
                flags=re.IGNORECASE,
            ))
        
        if (
            mentions(r"\blocator\b")
            and mentions(r"\bbranch(?:es)?\b|\batms?\b")
        ):
            return self.answer_branch_locator(selected)
        
        if mentions(r"\brouting[\s-]+number\b"):
            return self.answer_routing_number(selected)
        
        mentions_wallet = mentions(
            r"\bwallets?\b"
            r"|\b(?:apple|google|samsung)\s+pay\b"
            r"|\bmobile[\s-]+payments?\b"
        )

        if mentions_wallet:
            return self.answer_mobile_wallet_support(
                selected,
                question,
            )

        # Credit-card listings and rates.
        mentions_card_product = (
            mentions(r"\bcredit[\s-]+cards?\b")
            or mentions(
                r"\b(?:platinum|rewards)[\s-]+visa\b"
            )
        )

        asks_card_listing_or_rate = mentions(
            r"\b(aprs?|rates?|offer|available|types?)\b"
        )

        if mentions_card_product and asks_card_listing_or_rate:
            return self.answer_credit_cards(
                selected,
                question,
            )
        
        # Volunteer Time Off participation.
        if (
            mentions(r"\bvolunteer\s+time\s+off\b|\bvto\b")
            and mentions(r"\bhow\s+many\b.*\bemployees?\b")
        ):
            return self.answer_volunteer_participation(
                selected,
                question,
                reference_date=as_of,
            )

        # Forbes credit-union recognition.
        if (
            mentions(r"\bforbes\b")
            and not mentions(r"\b(employer|workplace)\b")
        ):
            return self.answer_forbes_recognition(selected)

        # Updating contact information.
        if (
            mentions(r"\b(update|change)\b")
            and mentions(
                r"\bcontact\s+(information|info|details)\b"
                r"|\b(mailing\s+address|phone\s+number|"
                r"email\s+address)\b"
            )
        ):
            return self.answer_contact_update(selected)

        # Home$tart program.
        if mentions(r"\bhome(?:\$|s)tart\b"):
            return self.answer_homestart(selected)

        # Membership eligibility.
        asks_membership_eligibility = mentions(
            r"\bwho\s+(?:can|may)\s+"
            r"(?:join|become\s+(?:a\s+)?(?:dupaco\s+)?member)\b"
            r"|\b(?:eligible|eligibility|qualif(?:y|ies|ied))\b.*"
            r"\b(?:join|membership|"
            r"become\s+(?:a\s+)?(?:dupaco\s+)?member)\b"
            r"|\bmembership\s+eligibility\b"
        )

        if asks_membership_eligibility:
            return self.answer_membership_eligibility(selected)

        # Online membership applications.
        if mentions(
            r"\bjoin\b.*\bonline\b"
            r"|\bonline\b.*\bjoin\b"
            r"|\bapply\b.*\bmembership\b"
        ):
            return self.answer_join_online(selected)

        # Total branch count.
        if mentions(
            r"\bhow\s+many\s+(?:\w+\s+){0,3}branch(?:es)?\b"
            r"|\b(?:number|count|total)\s+(?:of\s+)?"
            r"(?:\w+\s+){0,3}branch(?:es)?\b"
        ):
            return self.answer_branch_count(selected)

        is_branch_question = mentions(r"\bbranch(?:es)?\b")

        # Scheduled branch closures.
        asks_closure = mentions(
            r"\b(close|closed|closing|closure|shutdown)\b"
            r"|\bstill\s+open\b"
            r"|\bopen\s+(today|now)\b"
        )

        asks_daily_schedule = mentions(
            r"\b(hours?|time|daily|"
            r"monday|tuesday|wednesday|thursday|"
            r"friday|saturday|sunday)\b"
        )

        if (
            is_branch_question
            and asks_closure
            and not asks_daily_schedule
        ):
            return self.answer_branch_closure(
                selected,
                question,
            )

        # Branch addresses.
        if (
            is_branch_question
            and mentions(r"\baddress\b|\bwhere\s+is\b")
        ):
            return self.answer_branch_address(
                selected,
                question,
            )

        if (
            is_branch_question
            and mentions(r"\b(where|alternatives?|instead)\b")
            and mentions(
                r"\bfull[\s-]+service\b|\bbanking\b"
            )
        ):
            return self.answer_branch_alternatives(
                selected,
                question,
            )

        # Lobby and drive-up hours.
        if (
            mentions(r"\b(hours?|opening|closing)\b")
            and mentions(
                r"\b(lobby|branch(?:es)?)\b"
                r"|\bdrive[\s-]*(up|through|thru)\b"
            )
        ):
            return self.answer_branch_hours(
                selected,
                question,
            )

        # Mortgage rates.
        if (
            mentions(
                r"\b(mortgages?|arm)\b"
                r"|\b(home|construction)[\s-]+loans?\b"
            )
            and mentions(r"\b(rates?|apr)\b")
        ):
            return self.answer_mortgage_rate(
                selected,
                question,
            )

        # Certificate rates.
        if (
            mentions(r"\b(certificates?|cds?)\b")
            and mentions(r"\b(rates?|apy|yield)\b")
        ):
            return self.answer_certificate_rate(
                selected,
                question,
            )

        # Auto-loan rates.
        if (
            mentions(r"\b(auto|car|vehicle|motorcycle)\b")
            and mentions(r"\b(apr|rates?)\b")
        ):
            fields = self.parse_auto_question(question)

            if (
                fields["model_year"] is None
                or fields["term_months"] is None
            ):
                return Answer(
                    text="Please specify one vehicle model year "
                         "and one loan term in months.",
                    confident=False,
                )

            return self.answer_auto_rate(
                selected,
                fields["model_year"],
                fields["term_months"],
            )
        
        explicit_student_loan = mentions(
            r"\bstudent[\s-]+loans?\b"
        )

        education_context = mentions(
            r"\b(student|college|university)\b"
        )

        asks_financing = mentions(
            r"\b(loans?|financing|funding|borrow)\b"
        )

        explicit_personal_loan = mentions(
            r"\bpersonal[\s-]+loans?\b"
        )

        if (
            explicit_student_loan
            or (
                education_context
                and asks_financing
                and not explicit_personal_loan
            )
        ):
            return self.answer_student_loans(
                selected,
                question,
            )
        
        # Personal-loan rates: newly connected.
        if (
            mentions(r"\bpersonal[\s-]+loans?\b")
            and mentions(r"\b(apr|rates?|interest)\b")
        ):
            return self.answer_personal_loan_rate(
                selected,
                question,
            )

        # Checking, savings, and money-market rates.
        if (
            mentions(
                r"\b(checking|savings)\b"
                r"|\bmoney[\s-]+market\b"
            )
            and mentions(
                r"\b(rates?|apy|yield|interest|"
                r"pays?|earns?|returns?)\b"
            )
        ):
            return self.answer_deposit_rates(
                selected,
                question,
            )

        return Answer(
            text="I couldn't confirm an answer from the provided "
                 "snapshots. Please contact Dupaco for assistance.",
            confident=False,
        )
    
    def conflicts(self):
        grouped = {}

        for snapshot in sorted(
            self.snapshots,
            key=lambda item: item.taken_on,
        ):
            snapshot_conflicts = (
                self.find_auto_conflicts(snapshot)
                + self.find_checking_offer_conflicts(snapshot)
                + self.find_mortgage_conflicts(snapshot)
                + self.find_card_conflicts(snapshot)

            )

            for conflict in snapshot_conflicts:
                key = (
                    conflict.topic,
                    tuple(conflict.values),
                    conflict.resolution,
                )

                if key not in grouped:
                    grouped[key] = {
                        "conflict": conflict,
                        "dates": set(),
                        "sources": {},
                    }

                entry = grouped[key]
                entry["dates"].add(snapshot.taken_on)

                for source in conflict.sources:
                    source_key = (
                        source.url,
                        source.snapshot_id,
                        source.quote,
                    )
                    entry["sources"][source_key] = source

        report = []

        for entry in grouped.values():
            conflict = entry["conflict"]

            sources = sorted(
                entry["sources"].values(),
                key=lambda source: (
                    source.snapshot_id or "",
                    source.url,
                    source.quote or "",
                ),
            )

            observation_dates = ", ".join(
                sorted(entry["dates"])
            )

            report.append(
                Conflict(
                    topic=conflict.topic,
                    values=conflict.values,
                    sources=sources,
                    resolution=conflict.resolution,
                    reason=(
                        conflict.reason
                        + " Observed in snapshots dated: "
                        + observation_dates
                        + "."
                    ),
                )
            )

        return report

    def extract_auto_rates(self, markdown):
        rates = []

        for line in markdown.splitlines():
            if not line.strip().startswith("|"):
                continue

            cells = [
                cell.strip()
                for cell in line.strip().strip("|").split("|")
            ]

            if len(cells) != 3:
                continue

            model_years, term_text, rate_text = cells

            if "model year" not in model_years.lower():
                continue

            term_match = re.fullmatch(
                r"(\d+)\s+months",
                term_text,
                flags=re.IGNORECASE,
            )

            rate_match = re.search(
                r"(\d+(?:\.\d+)?)%\s*APR",
                rate_text,
                flags=re.IGNORECASE,
            )

            if not term_match or not rate_match:
                continue

            rates.append({
                "model_years": model_years,
                "term_months": int(term_match.group(1)),
                "apr": rate_match.group(1) + "%",
                "quote": line.strip(),
            })

        return rates

    def matches_model_year(self, model_years, target_year):
        text = model_years.lower()
        text = text.replace("–", "-").replace("—", "-")

        range_match = re.search(
            r"(\d{4})\s*-\s*(\d{2,4})\b",
            text,
        )

        if range_match:
            start_year = int(range_match.group(1))
            end_text = range_match.group(2)

            if len(end_text) == 2:
                end_year = (start_year // 100) * 100 + int(end_text)

                if end_year < start_year:
                    end_year += 100
            else:
                end_year = int(end_text)

            return start_year <= target_year <= end_year

        year_match = re.search(r"\b(\d{4})\b", text)

        if not year_match:
            return False

        year = int(year_match.group(1))

        if "and older" in text:
            return target_year <= year

        return target_year == year

    def parse_auto_question(self, question):
        text = question.lower()
        text = text.replace("–", "-").replace("—", "-")

        # Examples: "60-month", "60 months", "60 month"
        terms = {
            int(value)
            for value in re.findall(
                r"\b(\d{1,3})[\s-]+months?\b",
                text,
            )
        }

        year_patterns = [
            # "2025 model-year", "2025 model year"
            r"\b((?:19|20)\d{2})[\s-]+model[\s-]+year\b",

            # "2025 vehicle", "2025 car", "2025 model"
            r"\b((?:19|20)\d{2})[\s-]+"
            r"(?:vehicle|car|truck|motorcycle|model)\b",

            # "model year 2025", "model-year 2025"
            r"\bmodel[\s-]+year[\s-]+((?:19|20)\d{2})\b",
        ]

        years = set()

        for pattern in year_patterns:
            for value in re.findall(pattern, text):
                years.add(int(value))

        return {
            "model_year": next(iter(years)) if len(years) == 1 else None,
            "term_months": next(iter(terms)) if len(terms) == 1 else None,
        }


    def answer_auto_rate(self, snapshot, model_year, term_months):
        candidates = []

        for page in snapshot.pages:
            is_product = "/personal/loans/auto" in page.url
            is_calculator = (
                "/calculators/vehicle-affordability" in page.url
            )

            if not (is_product or is_calculator):
                continue

            for rate in self.extract_auto_rates(page.markdown):
                if rate["term_months"] != term_months:
                    continue

                if not self.matches_model_year(
                    rate["model_years"], model_year
                ):
                    continue

                candidates.append({
                    **rate,
                    "url": page.url,
                    "source_type": (
                        "product" if is_product else "calculator"
                    ),
                })

        product_records = [
            record
            for record in candidates
            if record["source_type"] == "product"
        ]

        if not product_records:
            return Answer(
                text="I couldn't find a product-page rate "
                     "for that model year and loan term.",
                confident=False,
            )

        product_rates = {
            record["apr"] for record in product_records
        }

        if len(product_rates) != 1:
            return Answer(
                text="The product pages disagree about this rate. "
                     "Please contact the credit union.",
                confident=False,
            )

        winner = product_records[0]
        all_rates = {record["apr"] for record in candidates}

        conflict_note = None

        if len(all_rates) > 1:
            conflict_note = (
                "The calculator and product-page rates disagree. "
                "The product-page rate table takes priority."
            )

        return Answer(
            text=(
                f"For a {model_year} model-year vehicle with a "
                f"{term_months}-month term, the advertised rate "
                f"is as low as {winner['apr']} APR, "
                "subject to approval."
            ),
            sources=[
                Source(
                    url=record["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=record["quote"],
                )
                for record in product_records
            ],
            confident=True,
            conflict_note=conflict_note,
        )


    def extract_certificate_rates(self, markdown):
        rates = []
        in_certificate_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text.startswith("|"):
                in_certificate_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 4
                and cells[0].lower() in {"certificate", "term"}
                and "dividend" in cells[1].lower()
                and "apy" in cells[2].lower()
                and "min" in cells[3].lower()
            ):
                in_certificate_table = True
                continue

            if not in_certificate_table or len(cells) != 4:
                continue

            name, dividend_text, apy_text, minimum = cells

            term_match = re.search(
                r"\b(\d+)[\s-]+months?\b",
                name,
                flags=re.IGNORECASE,
            )

            dividend_match = re.search(
                r"(\d+(?:\.\d+)?)%",
                dividend_text,
            )

            apy_match = re.search(
                r"(\d+(?:\.\d+)?)%",
                apy_text,
            )

            if not (term_match and dividend_match and apy_match):
                continue

            rates.append({
                "name": name,
                "term_months": int(term_match.group(1)),
                "is_jumbo": "jumbo" in name.lower(),
                "is_special": "special" in name.lower(),
                "dividend_rate": dividend_match.group(1) + "%",
                "apy": apy_match.group(1) + "%",
                "min_to_earn": minimum,
                "quote": text,
            })

        return rates


    def parse_certificate_question(self, question):
        text = question.lower()
        text = text.replace("–", "-").replace("—", "-")

        terms = {
            int(value)
            for value in re.findall(
                r"\b(\d+)[\s-]+months?\b",
                text,
            )
        }

        is_jumbo = None

        if re.search(r"\b(non[\s-]+jumbo|standard)\b", text):
            is_jumbo = False
        elif re.search(r"\bjumbo\b", text):
            is_jumbo = True

        is_special = None

        if re.search(r"\bregular\b", text):
            is_special = False

            if is_jumbo is None:
                is_jumbo = False
        elif re.search(r"\bspecial\b", text):
            is_special = True

        metric = "apy"

        if re.search(r"\b(dividend|interest)\s+rate\b", text):
            metric = "dividend_rate"

        return {
            "term_months": next(iter(terms)) if len(terms) == 1 else None,
            "multiple_terms": len(terms) > 1,
            "is_jumbo": is_jumbo,
            "is_special": is_special,
            "metric": metric,
        }


    def filter_certificate_rates(self, rates, fields):
        if fields["multiple_terms"]:
            return []

        matching = []

        for rate in rates:
            if (
                fields["term_months"] is not None
                and rate["term_months"] != fields["term_months"]
            ):
                continue

            if (
                fields["is_jumbo"] is not None
                and rate["is_jumbo"] != fields["is_jumbo"]
            ):
                continue

            if (
                fields["is_special"] is not None
                and rate["is_special"] != fields["is_special"]
            ):
                continue

            matching.append(rate)

        return matching


    def answer_certificate_rate(self, snapshot, question):
        fields = self.parse_certificate_question(question)

        if fields["multiple_terms"]:
            return Answer(
                text="Please request one certificate term "
                     "or ask for all certificate rates.",
                confident=False,
            )

        savings_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/savings-account"
                )
            ),
            None,
        )

        if savings_page is None:
            return Answer(
                text="I couldn't find the certificate rate page "
                     "in this snapshot.",
                confident=False,
            )
        
        wants_link = re.search(
            r"\b(link|url)\b",
            question,
            flags=re.IGNORECASE,
        )

        if wants_link:
            rates_url = savings_page.url.rstrip("/") + "#rates"

            # Use the section link only if the snapshot contains it.
            if rates_url not in savings_page.markdown:
                rates_url = savings_page.url

            return Answer(
                text=f"You can view certificate rates here: {rates_url}",
                sources=[
                    Source(
                        url=rates_url,
                        snapshot_id=snapshot.snapshot_id,
                    )
                ],
                confident=True,
            )

        rates = self.extract_certificate_rates(
            savings_page.markdown
        )

        matches = self.filter_certificate_rates(rates, fields)

        if not matches:
            return Answer(
                text="I couldn't find a listed rate matching "
                     "those certificate details.",
                confident=False,
            )

        metric = fields["metric"]
        metric_label = (
            "APY" if metric == "apy" else "dividend rate"
        )

        lines = []

        for rate in matches:
            name = rate["name"]

            if "certificate" not in name.lower():
                name += " Certificate"

            lines.append(
                f"{name}: {rate[metric]} {metric_label}; "
                f"minimum to earn {rate['min_to_earn']}."
            )

        return Answer(
            text="\n".join(lines),
            sources=[
                Source(
                    url=savings_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(
                        rate["quote"] for rate in matches
                    ),
                )
            ],
            confident=True,
        )


    def extract_mortgage_rates(self, markdown):
        rates = []
        seen = set()
        in_mortgage_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text.startswith("|"):
                in_mortgage_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 5
                and cells[0].lower() in {"program", "term"}
                and cells[1].lower() == "rate"
                and cells[2].lower() == "points"
                and cells[3].lower() == "apr"
            ):
                in_mortgage_table = True
                continue

            if not in_mortgage_table or len(cells) != 5:
                continue

            program, rate_text, points, apr_text, payment = cells

            rate_match = re.search(
                r"(\d+(?:\.\d+)?)%", rate_text
            )
            apr_match = re.search(
                r"(\d+(?:\.\d+)?)%", apr_text
            )

            if not rate_match or not apr_match:
                continue

            rate = rate_match.group(1) + "%"
            apr = apr_match.group(1) + "%"

            normalized_program = re.sub(
                r"\s+", " ", program.replace(",", "").lower()
            )

            key = (normalized_program, rate, apr, points)

            if key in seen:
                continue

            seen.add(key)
            amount_match = re.search(
                r"\$\s*([\d,]+(?:\.\d{1,2})?)\s+or\s+less\b",
                program,
                flags=re.IGNORECASE,
            )

            maximum_amount = (
                Decimal(amount_match.group(1).replace(",", ""))
                if amount_match else None
            )
            rates.append({
                "program": program,
                "rate": rate,
                "apr": apr,
                "points": points,
                "payment_example": payment,
                "quote": text,
                "maximum_amount": maximum_amount,
            })

        return rates

    def parse_mortgage_question(self, question):
        text = question.lower()
        text = text.replace("–", "-").replace("—", "-")

        arm_match = re.search(
            r"\b(\d+)\s*/\s*(\d+)\b",
            text,
        )

        loan_type = None

        if re.search(r"\bconstruction\b", text):
            loan_type = "construction"
        elif (
            arm_match
            or re.search(r"\barm\b|adjustable[\s-]+rate", text)
        ):
            loan_type = "adjustable"
        elif re.search(r"\bfixed\b", text):
            loan_type = "fixed"

        terms = {
            int(value)
            for value in re.findall(
                r"\b(\d+)[\s-]+years?\b",
                text,
            )
        }

        purpose = None

        if re.search(r"\b(refinance|refinancing|refi)\b", text):
            purpose = "refinance"
        elif re.search(r"\b(purchase|buy|buying)\b", text):
            purpose = "purchase"
        amount_matches = re.findall(
            r"\$\s*((?:\d{1,3}(?:,\d{3})+|\d+)"
            r"(?:\.\d{1,2})?)(?![\w,]|\.\d)",
            text,
        )

        amounts = {
            Decimal(value.replace(",", ""))
            for value in amount_matches
        }

        return {
            "loan_type": loan_type,
            "arm_structure": (
                f"{arm_match.group(1)}/{arm_match.group(2)}"
                if arm_match else None
            ),
            "term_years": (
                next(iter(terms)) if len(terms) == 1 else None
            ),
            "multiple_terms": len(terms) > 1,
            "purpose": purpose,
            "metric": (
                "apr" if re.search(r"\bapr\b", text) else "rate"
            ),
                        "loan_amount": (
                next(iter(amounts)) if len(amounts) == 1 else None
            ),
            "multiple_amounts": len(amounts) > 1,
                        "unparsed_amount": (
                text.count("$") != len(amount_matches)
            ),
        }


    def filter_mortgage_rates(self, rates, fields):
        if fields["multiple_terms"] or fields["multiple_amounts"]:
            return []

        matching = []

        for rate in rates:
            program_fields = self.parse_mortgage_question(
                rate["program"]
            )

            matches = True

            for field in [
                "loan_type",
                "arm_structure",
                "term_years",
                "purpose",
            ]:
                requested = fields[field]

                if (
                    requested is not None
                    and program_fields[field] != requested
                ):
                    matches = False
                    break

            if not matches:
                continue

            amount = fields["loan_amount"]
            maximum = rate["maximum_amount"]

            if (
                amount is not None
                and maximum is not None
                and amount > maximum
            ):
                continue

            matching.append(rate)

        return matching


    def answer_mortgage_rate(self, snapshot, question):
        fields = self.parse_mortgage_question(question)
        if fields["unparsed_amount"]:
            return Answer(
                text="Please write the mortgage amount as a "
                     "full dollar amount, such as $250,000.",
                confident=False,
            )

        if fields["multiple_terms"]:
            return Answer(
                text="Please specify one mortgage term.",
                confident=False,
            )
        if fields["multiple_amounts"]:
            return Answer(
                text="Please specify one mortgage loan amount.",
                confident=False,
            )

        home_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/loans/home-loans"
                )
            ),
            None,
        )

        if home_page is None:
            return Answer(
                text="I couldn't find the home-loan rate page "
                     "in this snapshot. Please contact a mortgage lender.",
                confident=False,
            )

        rates = self.extract_mortgage_rates(home_page.markdown)
        matches = self.filter_mortgage_rates(rates, fields)

        source = Source(
            url=home_page.url,
            snapshot_id=snapshot.snapshot_id,
        )

        if not matches:
            return Answer(
                text="I couldn't confirm a published rate for "
                     "the requested mortgage product in this "
                     "snapshot's home-loan rate table. "
                     "Please contact a mortgage lender.",
                sources=[source],
                confident=False,
            )

        wants_overview = (
            fields["loan_amount"] is None
            and (
                fields["loan_type"] is None
                or fields["term_years"] is None
                or fields["purpose"] is None
                or len(matches) > 1
            )
        )

        if wants_overview:
            def overview_order(record):
                program = self.parse_mortgage_question(
                    record["program"]
                )

                maximum = record["maximum_amount"]

                return (
                    program["purpose"] or "",
                    -(program["term_years"] or 0),
                    (
                        maximum
                        if maximum is not None
                        else Decimal("Infinity")
                    ),
                    record["program"],
                )

            overview_records = sorted(
                matches,
                key=overview_order,
            )

            lines = [
                "The snapshot's mortgage rate table lists "
                "these published programs and loan-amount examples:"
            ]

            for record in overview_records:
                lines.append(
                    f"{record['program']}: "
                    f"{record['rate']} interest rate; "
                    f"{record['apr']} APR."
                )

            lines.append(
                "These are published examples, not a personalized "
                "quote. Rates and APRs depend on the program, "
                "loan amount, and published conditions. "
                "Are you purchasing or refinancing, and what "
                "term and loan amount are you considering?"
            )

            return Answer(
                text="\n".join(lines),
                sources=[
                    Source(
                        url=home_page.url,
                        snapshot_id=snapshot.snapshot_id,
                        quote="\n".join(
                            record["quote"]
                            for record in overview_records
                        ),
                    )
                ],
                confident=True,
            )

        missing = []

        if fields["loan_type"] is None:
            missing.append("fixed or adjustable rate")

        if fields["term_years"] is None:
            missing.append("loan term")

        if fields["purpose"] is None:
            missing.append("purchase or refinance")

        if missing:
            return Answer(
                text="Please specify: " + ", ".join(missing) + ".",
                sources=[source],
                confident=False,
            )

        if len(matches) > 1:
            return Answer(
                text="Several loan-amount tiers match this request. "
                     "I can't confirm a single rate without resolving "
                     "the applicable tier. Please contact a mortgage lender.",
                sources=[source],
                confident=False,
            )

        winner = matches[0]
        metric = fields["metric"]
        label = "APR" if metric == "apr" else "interest rate"

        return Answer(
            text=(
                f"{winner['program']}: "
                f"{winner[metric]} {label}. "
                "Subject to approval and the published loan conditions."
            ),
            sources=[
                Source(
                    url=home_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=winner["quote"],
                )
            ],
            confident=True,
        )

    def extract_branches(self, markdown):
        branches = []
        seen = set()

        sections = re.split(
            r"(?m)(?=^###\s+)",
            markdown,
        )

        for section in sections:
            lines = [
                line.strip()
                for line in section.splitlines()
                if line.strip()
            ]

            if "Dupaco Branch" not in lines:
                continue

            for line in lines:
                address_match = re.fullmatch(
                    r"(?P<street>\d[^,\n]*),\s*"
                    r"(?P<city>[^,\n]+),\s*"
                    r"(?P<state>[A-Z]{2}),?\s*"
                    r"(?P<zip>\d{5}(?:-\d{4})?)",
                    line,
                )

                if not address_match:
                    continue

                if line in seen:
                    continue

                seen.add(line)

                branches.append({
                    "street": address_match.group("street"),
                    "city": address_match.group("city"),
                    "state": address_match.group("state"),
                    "zip": address_match.group("zip"),
                    "address": line,
                    "quote": line,
                })

        return branches

    def normalize_branch_text(self, text):
        words = re.findall(r"[a-z0-9]+", text.lower())

        abbreviations = {
            "ln": "lane",
            "rd": "road",
            "st": "street",
            "ave": "avenue",
            "blvd": "boulevard",
            "dr": "drive",
            "ct": "court",
            "pkwy": "parkway",
            "hwy": "highway",
        }

        return " ".join(abbreviations.get(word, word) for word in words)

    def match_branches(self, question, branches):
        question_text = (
            " " + self.normalize_branch_text(question) + " "
        )

        street_types = {
            "lane", "road", "street", "avenue",
            "boulevard", "drive", "court", "parkway",
            "highway",
        }

        candidates = []
        best_score = 0

        for branch in branches:
            city = self.normalize_branch_text(branch["city"])

            street = self.normalize_branch_text(
                branch["street"]
            ).split()

            # Remove the building number.
            if street and street[0].isdigit():
                street = street[1:]

            # Allow "Oldenburg branch" to match "Oldenburg Lane".
            if street and street[-1] in street_types:
                street = street[:-1]

            street_name = " ".join(street)

            city_match = (
                bool(city)
                and f" {city} " in question_text
            )

            street_match = (
                bool(street_name)
                and f" {street_name} " in question_text
            )

            score = int(city_match) + 2 * int(street_match)

            if score == 0:
                continue

            if score > best_score:
                candidates = [branch]
                best_score = score
            elif score == best_score:
                candidates.append(branch)

        return candidates

    def answer_branch_address(self, snapshot, question):
        contact_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/contact")
            ),
            None,
        )

        if contact_page is None:
            return Answer(
                text="I couldn't find the branch directory "
                     "in this snapshot. Please contact Dupaco.",
                confident=False,
            )

        branches = self.extract_branches(
            contact_page.markdown
        )

        matches = self.match_branches(question, branches)

        source = Source(
            url=contact_page.url,
            snapshot_id=snapshot.snapshot_id,
        )

        if not matches:
            return Answer(
                text="I couldn't identify that branch in the "
                     "snapshot's directory. Please confirm the "
                     "branch name or contact Dupaco.",
                sources=[source],
                confident=False,
            )

        if len(matches) > 1:
            return Answer(
                text="Several branches match. Which street "
                     "or branch location do you mean?",
                sources=[source],
                confident=False,
            )

        branch = matches[0]

        street = self.normalize_branch_text(
            branch["street"]
        ).title()

        address = (
            f"{street}, {branch['city']}, "
            f"{branch['state']} {branch['zip']}"
        )

        return Answer(
            text=address,
            sources=[
                Source(
                    url=contact_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=branch["quote"],
                )
            ],
            confident=True,
        )

    def extract_branch_hours(self, page):
        schedules = {
            "lobby": [],
            "drive_up": [],
        }

        published_match = re.search(
            r"(?m)^([A-Z][a-z]+ \d{1,2}, \d{4})\s*$",
            page.markdown,
        )

        active = None

        for line in page.markdown.splitlines():
            text = line.strip()

            heading = re.match(
                r"^\*\*(Lobby|Drive[\s-]*up)\*\*\s*(.*)$",
                text,
                flags=re.IGNORECASE,
            )

            if heading:
                label = heading.group(1).lower()
                active = (
                    "lobby" if label == "lobby" else "drive_up"
                )
                text = heading.group(2).strip()

            if not text:
                continue

            is_schedule = re.match(
                r"^(Monday|Tuesday|Wednesday|Thursday|"
                r"Friday|Saturday|Sunday)\b",
                text,
                flags=re.IGNORECASE,
            )

            if active and is_schedule:
                schedules[active].append(text)
            else:
                active = None

        return {
            "title": page.title,
            "url": page.url,
            "published_on": (
                published_match.group(1)
                if published_match else None
            ),
            "lobby": schedules["lobby"],
            "drive_up": schedules["drive_up"],
        }

    def answer_general_branch_hours(self, snapshot, service):
        records = self.branch_hours.get(
            snapshot.snapshot_id, []
        )

        unique = []
        seen = set()

        for record in records:
            schedule = record[service]

            if not schedule:
                continue

            key = tuple(
                re.sub(
                    r"\s+",
                    " ",
                    line.lower().replace("–", "-").replace("—", "-"),
                )
                for line in schedule
            )

            if key in seen:
                continue

            seen.add(key)
            unique.append(record)

        if not unique:
            return Answer(
                text="I couldn't confirm a published branch "
                     "schedule. Please contact Dupaco.",
                confident=False,
            )

        # Show two different examples when available.
        examples = [unique[0]]

        if len(unique) > 1:
            examples.append(unique[-1])

        label = "Lobby" if service == "lobby" else "Drive-up"

        lines = [
            f"{label} schedules differ across published branch "
            "announcements."
            if len(unique) > 1
            else f"A published {label.lower()} schedule is available.",

            "These are historical examples, not verified "
            "current hours:",
        ]

        sources = []

        for index, record in enumerate(examples, start=1):
            published = record["published_on"] or "date unavailable"

            lines.append(
                f"Example {index}, published {published}: "
                + "; ".join(record[service])
            )

            sources.append(
                Source(
                    url=record["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(record[service]),
                )
            )

        lines.append(
            "Which branch, or all branches, would you like "
            "to check? Please confirm current hours before visiting."
        )

        return Answer(
            text="\n".join(lines),
            sources=sources,
            confident=False,
        )
    
    def answer_branch_hours(self, snapshot, question):
        text = question.lower()

        wants_lobby = bool(re.search(r"\blobby\b", text))

        wants_drive_up = bool(re.search(
            r"\bdrive[\s-]*(up|through|thru)\b",
            text,
        ))

        if wants_lobby == wants_drive_up:
            return Answer(
                text="Would you like lobby hours or drive-up hours?",
                confident=False,
            )

        service = "lobby" if wants_lobby else "drive_up"

        # Remove general question wording. Remaining words may
        # identify a particular location, so don't use a generic
        # schedule when they are present.
        words = set(
            self.normalize_branch_text(question).split()
        )

        general_words = set(
            "what when are is do does can could would "
            "you your yours me tell please give show "
            "dupaco dupacos s the a an our us "
            "general usual typical all every each "
            "branch branches credit union "
            "keep have same different vary "
            "lobby drive up through thru driveup "
            "hours hour opening closing open close "
            "schedule schedules banking "
            "for at of in and or".split()
        )

        location_words = words - general_words

        if location_words:
            return Answer(
                text="I couldn't confirm hours for the requested "
                     "location. Please confirm the branch name "
                     "or contact Dupaco for its current schedule.",
                confident=False,
            )

        return self.answer_general_branch_hours(
            snapshot,
            service,
        )

    def extract_deposit_rates(self, markdown):
        rates = []
        in_deposit_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text.startswith("|"):
                in_deposit_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 6
                and cells[0].lower() == "account type"
                and cells[1].lower() == "balance tier"
                and "dividend" in cells[2].lower()
                and "apy" in cells[3].lower()
            ):
                in_deposit_table = True
                continue

            if not in_deposit_table or len(cells) != 6:
                continue

            (
                account,
                balance_tier,
                dividend_text,
                apy_text,
                minimum_open,
                minimum_earn,
            ) = cells

            dividend_match = re.search(
                r"(\d+(?:\.\d+)?)%", dividend_text
            )

            apy_match = re.search(
                r"(\d+(?:\.\d+)?)%", apy_text
            )

            if not dividend_match or not apy_match:
                continue

            rates.append({
                "account": account,
                "balance_tier": balance_tier,
                "dividend_rate": dividend_match.group(1) + "%",
                "apy": apy_match.group(1) + "%",
                "min_to_open": minimum_open,
                "min_to_earn": minimum_earn,
                "quote": text,
            })

        return rates

    def matches_balance_tier(self, tier, balance):
        text = tier.strip()
        text = text.replace("–", "-").replace("—", "-")
        text = text.replace("$", "").replace(",", "")

        amount = Decimal(str(balance))

        if amount < 0:
            return False

        # A dash means this row has no separate balance tier.
        if text == "-":
            return True

        range_match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)",
            text,
        )

        if range_match:
            minimum = Decimal(range_match.group(1))
            maximum = Decimal(range_match.group(2))

            return minimum <= amount <= maximum

        plus_match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*\+",
            text,
        )

        if plus_match:
            return amount >= Decimal(plus_match.group(1))

        # Unrecognized labels must not match automatically.
        return False
    
    def filter_deposit_rates(
        self,
        rates,
        account=None,
        balance=None,
        balance_range=None,
    ):
        def normalize_account(name):
            return re.sub(
                r"\s+",
                " ",
                name.strip().lower(),
            )

        matching = []

        if balance_range is not None:
            lower, upper = balance_range

            if lower < 0 or lower > upper:
                return []

        for rate in rates:
            if account is not None:
                if normalize_account(rate["account"]) != (
                    normalize_account(account)
                ):
                    continue

            if balance is not None:
                if not self.matches_balance_tier(
                    rate["balance_tier"],
                    balance,
                ):
                    continue

            if balance_range is not None:
                lower, upper = balance_range

                if not (
                    self.matches_balance_tier(
                        rate["balance_tier"], lower
                    )
                    and self.matches_balance_tier(
                        rate["balance_tier"], upper
                    )
                ):
                    continue

            matching.append(rate)

        return matching
    
    def parse_deposit_question(self, question, rates):
        def normalize(text):
            text = text.lower()

            # Recognize "First Rate Checking" as "1st Rate Checking".
            text = re.sub(r"\bfirst\s+rate\b", "1st rate", text)

            return " ".join(
                re.findall(r"[a-z0-9]+", text)
            )

        question_text = " " + normalize(question) + " "

        account_names = sorted({
            rate["account"]
            for rate in rates
        })

        named_accounts = [
            account
            for account in account_names
            if f" {normalize(account)} " in question_text
        ]

        accounts = named_accounts
        scope = "named" if named_accounts else "unspecified"

        if not named_accounts:
            groups = []

            for group in ["checking", "savings", "money market"]:
                if f" {group} " in question_text:
                    groups.append(group)

            if groups:
                scope = "general"

                accounts = [
                    account
                    for account in account_names
                    if any(
                        group in normalize(account)
                        for group in groups
                    )
                ]

        amount_matches = re.findall(
            r"\$\s*(\d[\d,]*(?:\.\d{1,2})?)(?![\w,]|\.\d)",
            question,
        )
        amounts = {
            Decimal(value.replace(",", ""))
            for value in amount_matches
        }

        balance_range = self.parse_balance_range(question)

        return {
            "accounts": accounts,
            "account_scope": scope,
            "balance": (
                next(iter(amounts))
                if len(amounts) == 1 and balance_range is None
                else None
            ),
            "balance_range": balance_range,
            "multiple_balances": (
                len(amounts) > 1 and balance_range is None
            ),
            "unparsed_amount": (
                question.count("$") != len(amount_matches)
            ),
        }

    def compare_deposit_rate(self, records, metric, target):
        label = "APY" if metric == "apy" else "dividend rate"
        accounts = {}

        for record in records:
            accounts.setdefault(
                record["account"], []
            ).append(record)

        lines = []

        for account, account_records in accounts.items():
            matching = [
                record
                for record in account_records
                if Decimal(record[metric].rstrip("%")) == target
            ]

            if matching:
                for record in matching:
                    lines.append(
                        f"{account}: {record[metric]} {label} "
                        f"is listed for balance tier "
                        f"{record['balance_tier']}."
                    )
            else:
                highest = max(
                    account_records,
                    key=lambda record: Decimal(
                        record[metric].rstrip("%")
                    ),
                )

                lines.append(
                    f"{account}: no matching percentage is listed. "
                    f"The highest {label} among the matching "
                    f"tiers is {highest[metric]}."
                )

        return lines

    def answer_deposit_rates(self, snapshot, question):
        if re.search(
            r"\b(business|commercial)\b",
            question,
            flags=re.IGNORECASE,
        ):
            return Answer(
                text="I couldn't confirm a business deposit "
                     "rate for this request. Please contact "
                     "Dupaco for business-account rates.",
                confident=False,
            )

        rates = []

        for page in snapshot.pages:
            if not page.url.rstrip("/").endswith((
                "/personal/checking-accounts",
                "/personal/savings-account",
            )):
                continue

            for rate in self.extract_deposit_rates(page.markdown):
                rates.append({
                    **rate,
                    "url": page.url,
                })

        fields = self.parse_deposit_question(question, rates)

        if fields["unparsed_amount"]:
            return Answer(
                text="Please write the balance as a full dollar "
                     "amount, such as $15,000.",
                confident=False,
            )

        if fields["multiple_balances"]:
            return Answer(
                text="Please request one balance at a time "
                     "or ask for all account tiers.",
                confident=False,
            )

        if fields["balance_range"] is not None:
            lower, upper = fields["balance_range"]

            if lower > upper:
                return Answer(
                    text="Please put the smaller balance first "
                         "and the larger balance second.",
                    confident=False,
                )

        if not fields["accounts"]:
            return Answer(
                text="I couldn't identify the requested account "
                     "in this snapshot's rate tables.",
                confident=False,
            )

        matches = []

        for account in fields["accounts"]:
            matches.extend(
                self.filter_deposit_rates(
                    rates,
                    account=account,
                    balance=fields["balance"],
                    balance_range=fields["balance_range"],
                )
            )

        if not matches:
            return Answer(
                text="I couldn't find one published tier covering "
                     "the requested balance or entire range. "
                     "Please specify one balance or ask for "
                     "all account tiers.",
                confident=False,
            )

        wants_dividend_rate = re.search(
            r"\bdividend\s+rate\b|\bnominal\s+interest\s+rate\b",
            question,
            flags=re.IGNORECASE,
        )

        metric = "dividend_rate" if wants_dividend_rate else "apy"
        label = "dividend rate" if wants_dividend_rate else "APY"

        percentages = {
            Decimal(value)
            for value in re.findall(
                r"\b(\d+(?:\.\d+)?)\s*(?:%|percent\b)",
                question,
                flags=re.IGNORECASE,
            )
        }

        asks_exact_match = re.search(
            r"\b(any|does|do|pays?|earns?)\b",
            question,
            flags=re.IGNORECASE,
        )

        asks_range_comparison = re.search(
            r"\b(above|below|over|under|higher|lower|"
            r"more|less|least|most|between)\b",
            question,
            flags=re.IGNORECASE,
        )

        if (
            len(percentages) == 1
            and asks_exact_match
            and not asks_range_comparison
        ):
            lines = self.compare_deposit_rate(
                matches,
                metric,
                next(iter(percentages)),
            )

            if fields["account_scope"] == "general":
                lines.insert(
                    0,
                    "These are separate account products:",
                )
                lines.append(
                    "Which specific account did you mean?"
                )
        else:
            lines = [
                f"{rate['account']} — "
                f"balance tier {rate['balance_tier']}: "
                f"{rate[metric]} {label}."
                for rate in matches
            ]

        lines.append(
            "Rates are subject to the account's published "
            "conditions and minimum-balance requirements."
        )

        quotes_by_url = {}

        for rate in matches:
            quotes_by_url.setdefault(
                rate["url"], []
            ).append(rate["quote"])

        return Answer(
            text="\n".join(lines),
            sources=[
                Source(
                    url=url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(quotes),
                )
                for url, quotes in quotes_by_url.items()
            ],
            confident=True,
        )

    def extract_sections(self, markdown):
        headings = list(re.finditer(
            r"^(#{1,6})\s+(.+)$",
            markdown,
            flags=re.MULTILINE,
        ))

        sections = []

        for index, heading in enumerate(headings):
            end = (
                headings[index + 1].start()
                if index + 1 < len(headings)
                else len(markdown)
            )

            sections.append({
                "heading": heading.group(2).strip(),
                "level": len(heading.group(1)),
                "text": markdown[heading.end():end].strip(),
                "quote": markdown[heading.start():end].strip(),
            })

        return sections

    def find_charter_geography(self, snapshot):
        for page in snapshot.pages:
            if not page.url.rstrip("/").endswith(
                "/gift-of-innovation-grant"
            ):
                continue

            lines = page.markdown.splitlines()

            for index, line in enumerate(lines):
                lower = line.lower()

                if not (
                    "credit union" in lower
                    and "charter area:" in lower
                ):
                    continue

                base_indent = len(line) - len(line.lstrip())
                geography = []

                for following in lines[index + 1:]:
                    if not following.strip():
                        continue

                    indent = len(following) - len(following.lstrip())

                    if indent <= base_indent:
                        break

                    cleaned = following.replace("**", "").strip()

                    if re.match(
                        r"^-\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*:",
                        cleaned,
                    ):
                        geography.append(cleaned)

                if geography:
                    return {
                        "text": "\n".join(geography),
                        "url": page.url,
                        "quote": line.strip() + "\n"
                                 + "\n".join(geography),
                    }

        return None

    def answer_membership_eligibility(self, snapshot):
        join_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/about/join")
            ),
            None,
        )

        if join_page is None:
            return Answer(
                text="I couldn't confirm membership eligibility "
                     "from this snapshot. Please contact Dupaco.",
                confident=False,
            )

        eligibility = next(
            (
                section
                for section in self.extract_sections(
                    join_page.markdown
                )
                if section["text"]
                and re.search(
                    r"eligible.*join|who can join",
                    section["heading"],
                    flags=re.IGNORECASE,
                )
            ),
            None,
        )

        if eligibility is None:
            return Answer(
                text="I couldn't identify the membership "
                     "eligibility rules. Please contact Dupaco.",
                confident=False,
            )

        lines = [eligibility["text"]]

        sources = [
            Source(
                url=join_page.url,
                snapshot_id=snapshot.snapshot_id,
                quote=eligibility["quote"],
            )
        ]

        geography = self.find_charter_geography(snapshot)

        if geography:
            lines.append(
                "For the geographic eligibility route, "
                "the website separately identifies the credit "
                "union's charter area as:\n"
                + geography["text"]
            )

            sources.append(
                Source(
                    url=geography["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=geography["quote"],
                )
            )
        else:
            lines.append(
                "I couldn't verify the charter-area county "
                "list from this snapshot."
            )

        lines.append(
            "For a specific address or individual situation, "
            "please confirm eligibility with Dupaco."
        )

        return Answer(
            text="\n\n".join(lines),
            sources=sources,
            confident=True,
        )

    def answer_homestart(self, snapshot):
        program_pattern = r"\bhome(?:\$|s)tart\b"
        evidence = []

        for page in snapshot.pages:
            if not re.search(
                program_pattern,
                page.title,
                flags=re.IGNORECASE,
            ):
                continue

            # Exclude related-article recommendations.
            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            for paragraph in body.split("\n\n"):
                mentions_program = re.search(
                    program_pattern,
                    paragraph,
                    flags=re.IGNORECASE,
                )

                mentions_amount = re.search(
                    r"\$\s*\d",
                    paragraph,
                )

                describes_assistance = re.search(
                    r"down payment|closing costs|assistance",
                    paragraph,
                    flags=re.IGNORECASE,
                )

                if (
                    mentions_program
                    and mentions_amount
                    and describes_assistance
                ):
                    evidence.append({
                        "text": paragraph.strip(),
                        "url": page.url,
                    })

        if not evidence:
            return Answer(
                text="I couldn't confirm the Home$tart program "
                     "details in this snapshot. Please contact "
                     "a Dupaco mortgage lender.",
                confident=False,
            )

        descriptions = {
            item["text"] for item in evidence
        }

        if len(descriptions) > 1:
            return Answer(
                text="I found multiple Home$tart descriptions "
                     "and couldn't resolve them confidently. "
                     "Please contact a Dupaco mortgage lender.",
                confident=False,
            )

        return Answer(
            text=(
                evidence[0]["text"]
                + "\nPlease confirm current funding availability "
                  "and individual eligibility with a Dupaco "
                  "mortgage lender."
            ),
            sources=[
                Source(
                    url=item["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=item["text"],
                )
                for item in evidence
            ],
            confident=True,
        )

    def answer_contact_update(self, snapshot):
        contact_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/contact")
            ),
            None,
        )

        if contact_page is None:
            return Answer(
                text="I couldn't confirm account-support "
                     "instructions in this snapshot.",
                confident=False,
            )

        support_paragraph = next(
            (
                paragraph.strip()
                for paragraph in contact_page.markdown.split("\n\n")
                if "specific account question" in paragraph.lower()
                and "shine" in paragraph.lower()
                and "contact us" in paragraph.lower()
            ),
            None,
        )

        phone_line = re.search(
            r"^\*\*Phone:\*\*\s*(.+)$",
            contact_page.markdown,
            flags=re.MULTILINE | re.IGNORECASE,
        )

        phone_match = (
            re.search(
                r"\b\d{3}-\d{3}-\d{4}\b",
                phone_line.group(1),
            )
            if phone_line else None
        )

        lines = []
        quotes = []

        if support_paragraph:
            lines.append(
                "For help updating your contact information, "
                "use the Contact Us tab inside Shine Online "
                "or Mobile Banking."
            )
            quotes.append(support_paragraph)

        if phone_match:
            lines.append(
                f"You can also call Dupaco at {phone_match.group(0)}."
            )
            quotes.append(phone_line.group(0))

        if not lines:
            return Answer(
                text="I couldn't confirm account-support "
                     "instructions in this snapshot.",
                confident=False,
            )

        lines.append(
            "The snapshot does not show the exact steps "
            "for editing those details."
        )

        return Answer(
            text=" ".join(lines),
            sources=[
                Source(
                    url=contact_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(quotes),
                )
            ],
            confident=True,
        )

    def extract_branch_counts(self, snapshot):
        records = []

        for page in snapshot.pages:
            if "/newsroom/" not in page.url:
                continue

            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            # Read the article date before its main heading.
            introduction = body.split("\n# ", 1)[0]

            date_match = re.search(
                r"^([A-Z][a-z]+ \d{1,2}, \d{4})\s*$",
                introduction,
                flags=re.MULTILINE,
            )

            if not date_match:
                continue

            try:
                published_on = datetime.strptime(
                    date_match.group(1),
                    "%B %d, %Y",
                ).date().isoformat()
            except ValueError:
                continue

            if published_on > snapshot.taken_on:
                continue

            for paragraph in body.split("\n\n"):
                if "dupaco community credit union" not in (
                    paragraph.lower()
                ):
                    continue

                count_matches = re.finditer(
                    r"\b(\d+)\s+branch\s+office\s+locations\b",
                    paragraph,
                    flags=re.IGNORECASE,
                )

                for match in count_matches:
                    records.append({
                        "count": int(match.group(1)),
                        "published_on": published_on,
                        "url": page.url,
                        "snapshot_id": snapshot.snapshot_id,
                        "quote": paragraph.strip(),
                    })

        return records

    def answer_branch_count(self, snapshot):
        records = self.extract_branch_counts(snapshot)

        if not records:
            return Answer(
                text="I couldn't confirm a total branch count "
                     "from dated statements in this snapshot.",
                confident=False,
            )

        newest_date = max(
            record["published_on"]
            for record in records
        )

        newest_records = [
            record
            for record in records
            if record["published_on"] == newest_date
        ]

        counts = {
            record["count"]
            for record in newest_records
        }

        if len(counts) != 1:
            return Answer(
                text="The most recent dated statements disagree "
                     "about the branch count. Please contact "
                     "Dupaco to confirm.",
                confident=False,
            )

        count = next(iter(counts))

        return Answer(
            text=(
                f"Dupaco reports {count} branch office locations "
                f"in the most recent dated statement found in "
                f"this snapshot, published {newest_date}."
            ),
            sources=[
                Source(
                    url=record["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=record["quote"],
                )
                for record in newest_records
            ],
            confident=True,
        )

    def model_year_bounds(self, label):
        text = label.lower()
        text = text.replace("–", "-").replace("—", "-")

        range_match = re.search(
            r"\b(\d{4})\s*-\s*(\d{2,4})\b",
            text,
        )

        if range_match:
            start = int(range_match.group(1))
            end_text = range_match.group(2)

            if len(end_text) == 2:
                end = (start // 100) * 100 + int(end_text)

                if end < start:
                    end += 100
            else:
                end = int(end_text)

            return (start, end) if start <= end else None

        year_match = re.search(r"\b(\d{4})\b", text)

        if not year_match:
            return None

        year = int(year_match.group(1))

        if "and older" in text:
            return (0, year)

        return (year, year)

    def find_auto_conflicts(self, snapshot):
        records = []

        for page in snapshot.pages:
            is_product = "/personal/loans/auto" in page.url
            is_calculator = (
                "/calculators/vehicle-affordability" in page.url
            )

            if not (is_product or is_calculator):
                continue

            for rate in self.extract_auto_rates(page.markdown):
                bounds = self.model_year_bounds(
                    rate["model_years"]
                )

                if bounds is None:
                    continue

                records.append({
                    **rate,
                    "start_year": bounds[0],
                    "end_year": bounds[1],
                    "url": page.url,
                    "source_type": (
                        "product" if is_product else "calculator"
                    ),
                })

        conflicts = []

        terms = sorted({
            record["term_months"] for record in records
        })

        for term in terms:
            term_records = [
                record
                for record in records
                if record["term_months"] == term
            ]

            # Split ranges wherever any source's tier changes.
            boundaries = sorted({
                boundary
                for record in term_records
                for boundary in (
                    record["start_year"],
                    record["end_year"] + 1,
                )
            })

            for start, following in zip(
                boundaries,
                boundaries[1:],
            ):
                end = following - 1

                matching = [
                    record
                    for record in term_records
                    if record["start_year"] <= start
                    and record["end_year"] >= end
                ]

                product_records = [
                    record
                    for record in matching
                    if record["source_type"] == "product"
                ]

                if len(matching) < 2:
                    continue

                values = {
                    record["apr"] for record in matching
                }

                if len(values) < 2:
                    continue

                product_values = {
                    record["apr"] for record in product_records
                }

                resolution = (
                    next(iter(product_values))
                    if len(product_values) == 1
                    else None
                )

                year_label = (
                    f"{end} and older"
                    if start == 0
                    else str(start)
                    if start == end
                    else f"{start}-{end}"
                )

                evidence = {
                    (record["url"], record["quote"])
                    for record in matching
                }

                conflicts.append(
                    Conflict(
                        topic=(
                            f"{term}-month auto loan APR, "
                            f"{year_label} model years"
                        ),
                        values=sorted(
                            values,
                            key=lambda value: Decimal(
                                value.rstrip("%")
                            ),
                        ),
                        sources=[
                            Source(
                                url=url,
                                snapshot_id=snapshot.snapshot_id,
                                quote=quote,
                            )
                            for url, quote in sorted(evidence)
                        ],
                        resolution=resolution,
                        reason=(
                            "For the same term and overlapping "
                            "model years, sources disagree. "
                            "The product-page rate table takes "
                            "priority over the calculator."
                            if resolution is not None
                            else
                            "Matching product-page rates disagree; "
                            "resolution requires review."
                            if product_values
                            else
                            "Matching calculator rates disagree, "
                            "and no product-page rate is available "
                            "to resolve them."
                        ),
                    )
                )
        return conflicts

    def extract_branch_closures(self, snapshot):
        events = []

        for page in snapshot.pages:
            if "/newsroom/" not in page.url:
                continue

            if not re.search(
                r"\bbranch\b.*\bclos(?:ure|ing)\b",
                page.title,
                flags=re.IGNORECASE,
            ):
                continue

            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            for paragraph in body.split("\n\n"):
                date_match = re.search(
                    r"\bwill\s+close\s+"
                    r"([A-Z][a-z]+ \d{1,2}, \d{4})",
                    paragraph,
                )

                if not date_match:
                    continue

                try:
                    closure_date = datetime.strptime(
                        date_match.group(1),
                        "%B %d, %Y",
                    ).date().isoformat()
                except ValueError:
                    continue
                
                branch_match = re.search(
                    r"\bplans?\s+(.+?)\s+branch\s+closure\b",
                    page.title,
                    flags=re.IGNORECASE,
                )

                events.append({
                    "title": page.title,
                    "closure_date": closure_date,
                    "date_text": date_match.group(1),
                    "event_type": "scheduled_closure",
                    "url": page.url,
                    "snapshot_id": snapshot.snapshot_id,
                    "quote": paragraph.strip(),
                    "branch_name": (
                        branch_match.group(1)
                        if branch_match else None
                    ),
                })

        return events
    def answer_branch_closure(self, snapshot, question):
        question_text = (
            " " + self.normalize_branch_text(question) + " "
        )

        matches = []

        for event in self.extract_branch_closures(snapshot):
            if not event["branch_name"]:
                continue

            branch_name = self.normalize_branch_text(
                event["branch_name"]
            )

            if f" {branch_name} " in question_text:
                matches.append(event)

        if not matches:
            return Answer(
                text="I couldn't confirm a closure announcement "
                     "for that branch in this snapshot. "
                     "Please contact Dupaco.",
                confident=False,
            )

        dates = {
            event["closure_date"] for event in matches
        }

        if len(dates) != 1:
            return Answer(
                text="I found different scheduled closure dates "
                     "for this branch and couldn't resolve them. "
                     "Please contact Dupaco.",
                confident=False,
            )

        event = matches[0]

        timing = (
            "is scheduled"
            if event["closure_date"] > snapshot.taken_on
            else "was scheduled"
        )

        return Answer(
            text=(
                f"According to Dupaco's announcement, the "
                f"{event['branch_name']} branch {timing} "
                f"to close {event['date_text']}. "
                f"This answer uses the snapshot dated "
                f"{snapshot.taken_on}; I can't independently "
                "confirm its current operating status."
            ),
            sources=[
                Source(
                    url=item["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=item["quote"],
                )
                for item in matches
            ],
            confident=False,
        )

    def answer_join_online(self, snapshot):
        join_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/about/join")
            ),
            None,
        )

        if join_page is None:
            return Answer(
                text="I couldn't confirm the online membership "
                     "application link in this snapshot.",
                confident=False,
            )

        links = re.findall(
            r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
            join_page.markdown,
        )

        application_links = {}

        for label, url in links:
            if re.fullmatch(
                r"become\s+a\s+member|join(?:\s+dupaco)?",
                label.strip(),
                flags=re.IGNORECASE,
            ):
                application_links[url] = f"[{label}]({url})"

        if len(application_links) != 1:
            return Answer(
                text="I couldn't identify one unambiguous "
                     "membership application link. "
                     "Please contact Dupaco.",
                confident=False,
            )

        url, supporting_link = next(
            iter(application_links.items())
        )

        return Answer(
            text=f"Start your online membership application here: {url}",
            sources=[
                Source(
                    url=join_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=supporting_link,
                )
            ],
            confident=True,
        )
    def extract_forbes_credit_union_recognition(self, snapshot):
        records = []

        for page in snapshot.pages:
            title = page.title.lower()

            if "/newsroom/" not in page.url:
                continue

            if "forbes" not in title or "credit union" not in title:
                continue

            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            introduction = body.split("\n# ", 1)[0]

            date_match = re.search(
                r"^([A-Z][a-z]+ \d{1,2}, \d{4})\s*$",
                introduction,
                flags=re.MULTILINE,
            )

            if not date_match:
                continue

            try:
                published_on = datetime.strptime(
                    date_match.group(1),
                    "%B %d, %Y",
                ).date().isoformat()
            except ValueError:
                continue

            if published_on > snapshot.taken_on:
                continue

            description = next(
                (
                    paragraph.strip()
                    for paragraph in body.split("\n\n")
                    if re.search(
                        r"\bforbes\b",
                        paragraph,
                        flags=re.IGNORECASE,
                    )
                    and re.search(
                        r"\btop[\s-]+rated\s+credit\s+unions\b",
                        paragraph,
                        flags=re.IGNORECASE,
                    )
                ),
                None,
            )

            if description:
                records.append({
                    "published_on": published_on,
                    "description": description,
                    "url": page.url,
                    "snapshot_id": snapshot.snapshot_id,
                    "award_type": "credit_union_recognition",
                })

        return records
    def answer_forbes_recognition(self, snapshot):
        records = (
            self.extract_forbes_credit_union_recognition(snapshot)
        )

        if not records:
            return Answer(
                text="I couldn't confirm Forbes credit-union "
                     "recognition from this snapshot.",
                confident=False,
            )

        newest_date = max(
            record["published_on"] for record in records
        )

        latest_records = [
            record
            for record in records
            if record["published_on"] == newest_date
        ]

        descriptions = {
            record["description"]
            for record in latest_records
        }

        if len(descriptions) != 1:
            return Answer(
                text="The latest Forbes credit-union statements "
                     "differ, and I couldn't resolve them "
                     "confidently.",
                confident=False,
            )

        description = next(iter(descriptions))

        return Answer(
            text=(
                f"The latest dated Forbes credit-union "
                f"announcement found in this snapshot was "
                f"published {newest_date}:\n"
                f"{description}\n"
                "The recognition count is reported as of "
                "that publication."
            ),
            sources=[
                Source(
                    url=record["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=record["description"],
                )
                for record in latest_records
            ],
            confident=True,
        )

    def extract_volunteer_participation(self, snapshot):
        records = []

        for page in snapshot.pages:
            if "/newsroom/" not in page.url:
                continue

            if "volunteer" not in page.title.lower():
                continue

            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            introduction = body.split("\n# ", 1)[0]

            date_match = re.search(
                r"^([A-Z][a-z]+ \d{1,2}, \d{4})\s*$",
                introduction,
                flags=re.MULTILINE,
            )

            if not date_match:
                continue

            try:
                published_on = datetime.strptime(
                    date_match.group(1),
                    "%B %d, %Y",
                ).date().isoformat()
            except ValueError:
                continue

            if published_on > snapshot.taken_on:
                continue

            for line in body.splitlines():
                cleaned = line.replace("**", "")

                if not re.search(
                    r"\bVolunteer\s+Time\s+Off\b",
                    cleaned,
                    flags=re.IGNORECASE,
                ):
                    continue

                match = re.search(
                    r"\b(\d+)\s+Dupaco\s+employees\s+used\b"
                    r".*?\bin\s+((?:19|20)\d{2})\b",
                    cleaned,
                    flags=re.IGNORECASE,
                )

                if not match:
                    continue

                records.append({
                    "employee_count": int(match.group(1)),
                    "reporting_year": int(match.group(2)),
                    "published_on": published_on,
                    "url": page.url,
                    "snapshot_id": snapshot.snapshot_id,
                    "quote": line.strip(),
                })

        return records

    def answer_volunteer_participation(
        self,
        snapshot,
        question,
        reference_date=None,
    ):
        records = self.extract_volunteer_participation(snapshot)

        if not records:
            return Answer(
                text="I couldn't confirm Volunteer Time Off "
                     "participation counts in this snapshot.",
                confident=False,
            )

        explicit_years = {
            int(value)
            for value in re.findall(
                r"\b((?:19|20)\d{2})\b",
                question,
            )
        }

        if len(explicit_years) > 1:
            return Answer(
                text="Please specify one reporting year.",
                confident=False,
            )

        requested_year = (
            next(iter(explicit_years))
            if explicit_years else None
        )

        explanation = ""

        if requested_year is None and re.search(
            r"\blast\s+year\b",
            question,
            flags=re.IGNORECASE,
        ):
            reference_date = reference_date or snapshot.taken_on
            requested_year = int(reference_date[:4]) - 1

            explanation = (
                f"Using {reference_date} as the reference date, "
                f"'last year' means {requested_year}. "
            )

        matches = [
            record
            for record in records
            if record["reporting_year"] == requested_year
        ]

        if matches:
            newest_date = max(
                record["published_on"] for record in matches
            )

            newest = [
                record
                for record in matches
                if record["published_on"] == newest_date
            ]

            counts = {
                record["employee_count"] for record in newest
            }

            if len(counts) != 1:
                return Answer(
                    text="The latest reports disagree about "
                         "participation for that year. "
                         "Please contact Dupaco.",
                    confident=False,
                )

            count = next(iter(counts))

            return Answer(
                text=(
                    explanation
                    + f"In {requested_year}, {count} Dupaco "
                      "employees used Volunteer Time Off."
                ),
                sources=[
                    Source(
                        url=record["url"],
                        snapshot_id=snapshot.snapshot_id,
                        quote=record["quote"],
                    )
                    for record in newest
                ],
                confident=True,
            )

        lines = [explanation] if explanation else []

        if requested_year is not None:
            lines.append(
                f"I couldn't confirm a {requested_year} count "
                "from the extracted reports."
            )

        lines.append("The extracted reports contain:")

        for record in sorted(
            records,
            key=lambda item: (
                item["reporting_year"],
                item["published_on"],
            ),
        ):
            lines.append(
                f"{record['reporting_year']}: "
                f"{record['employee_count']} employees."
            )

        lines.append("Which reporting year did you mean?")

        return Answer(
            text="\n".join(lines),
            sources=[
                Source(
                    url=record["url"],
                    snapshot_id=snapshot.snapshot_id,
                    quote=record["quote"],
                )
                for record in records
            ],
            confident=False,
        )

    def extract_personal_card_rates(self, markdown):
        records = []
        seen = set()

        for section in self.extract_sections(markdown):
            card_name = section["heading"].strip()

            if not re.fullmatch(
                r".+\s+Visa",
                card_name,
                flags=re.IGNORECASE,
            ):
                continue

            for line in section["text"].splitlines():
                if re.search(
                    r"\bintro(?:ductory)?\b",
                    line,
                    flags=re.IGNORECASE,
                ):
                    continue

                match = re.search(
                    r"(\d+(?:\.\d+)?)%\s*[–—-]\s*"
                    r"(\d+(?:\.\d+)?)%\s*APR\b",
                    line,
                    flags=re.IGNORECASE,
                )

                if not match:
                    continue

                key = (
                    card_name,
                    match.group(1),
                    match.group(2),
                )

                if key in seen:
                    continue

                seen.add(key)

                records.append({
                    "card": card_name,
                    "customer_type": "personal",
                    "rate_type": "standard",
                    "apr_min": match.group(1) + "%",
                    "apr_max": match.group(2) + "%",
                    "quote": line.strip(),
                })

        return records

    def extract_business_card_rates(self, markdown):
        records = []
        in_card_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text.startswith("|"):
                in_card_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 2
                and cells[0].lower() == "card type"
                and cells[1].lower() == "apr"
            ):
                in_card_table = True
                continue

            if not in_card_table or len(cells) != 2:
                continue

            card_name, apr_text = cells

            match = re.search(
                r"(\d+(?:\.\d+)?)%",
                apr_text,
            )

            if not match:
                continue

            records.append({
                "card": card_name,
                "customer_type": "business",
                "rate_type": "standard",
                "apr_min": match.group(1) + "%",
                "apr_max": match.group(1) + "%",
                "quote": text,
            })

        return records

    def answer_credit_cards(self, snapshot, question):
        records = []

        extractors = {
            "/personal/credit-cards": self.extract_personal_card_rates,
            "/business/credit-cards": self.extract_business_card_rates,
        }

        for page in snapshot.pages:
            for path, extractor in extractors.items():
                if not page.url.rstrip("/").endswith(path):
                    continue

                for record in extractor(page.markdown):
                    records.append({
                        **record,
                        "url": page.url,
                    })

        if re.search(
            r"\bintro(?:ductory)?\b|\bbalance[\s-]+transfer\b",
            question,
            flags=re.IGNORECASE,
        ):
            return Answer(
                text="Introductory and balance-transfer offers "
                     "have separate conditions. I haven't "
                     "confirmed those offer details for this request.",
                confident=False,
            )

        asks_business = bool(re.search(
            r"\bbusiness\b", question, flags=re.IGNORECASE
        ))

        asks_personal = bool(re.search(
            r"\bpersonal\b", question, flags=re.IGNORECASE
        ))

        named_cards = self.named_cards_in_question(
            question,
            records,
        )

        explicitly_requests_both_types = (
            asks_business and asks_personal
        )

        if named_cards and not explicitly_requests_both_types:
            records = [
                record
                for record in records
                if record["card"] in named_cards
            ]

        elif asks_business != asks_personal:
            customer_type = (
                "business" if asks_business else "personal"
            )

            records = [
                record
                for record in records
                if record["customer_type"] == customer_type
            ]

        names_requested = [
            name
            for name in ["platinum", "rewards"]
            if re.search(
                rf"\b{name}\b",
                question,
                flags=re.IGNORECASE,
            )
        ]

        if len(names_requested) == 1:
            records = [
                record
                for record in records
                if names_requested[0] in record["card"].lower()
            ]

        if not records:
            return Answer(
                text="I couldn't confirm matching credit-card "
                     "APRs from this snapshot's product pages.",
                confident=False,
            )

        lines = ["Published standard credit-card APRs:"]

        quotes_by_url = {}

        for record in records:
            apr = record["apr_min"]

            if record["apr_min"] != record["apr_max"]:
                apr += "–" + record["apr_max"]

            lines.append(
                f"{record['card']} "
                f"({record['customer_type']}): {apr} APR."
            )

            quotes_by_url.setdefault(
                record["url"], []
            ).append(record["quote"])

        lines.append(
            "These are standard APRs. Applicable rates and "
            "conditions are governed by the published card terms."
        )

        return Answer(
            text="\n".join(lines),
            sources=[
                Source(
                    url=url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(quotes),
                )
                for url, quotes in quotes_by_url.items()
            ],
            confident=True,
        )

    def extract_personal_loan_rates(self, markdown):
        records = []
        in_rate_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text.startswith("|"):
                in_rate_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 2
                and cells[0].lower() == "term"
                and "apr" in cells[1].lower()
            ):
                in_rate_table = True
                continue

            if not in_rate_table or len(cells) != 2:
                continue

            term_text, apr_text = cells

            term_match = re.fullmatch(
                r"(\d+)\s+months?",
                term_text,
                flags=re.IGNORECASE,
            )

            apr_match = re.search(
                r"(\d+(?:\.\d+)?)%",
                apr_text,
            )

            if not term_match or not apr_match:
                continue

            records.append({
                "term_months": int(term_match.group(1)),
                "apr": apr_match.group(1) + "%",
                "quote": text,
            })

        return records

    def answer_personal_loan_rate(self, snapshot, question):
        if re.search(
            r"\bshare[\s-]+secured\b"
            r"|\bcredit[\s-]+coach\b"
            r"|\bsecured\b",
            question,
            flags=re.IGNORECASE,
        ):
            return Answer(
                text="That loan type has separate conditions. "
                     "I couldn't confirm its applicable APR "
                     "from the standard personal-loan table.",
                confident=False,
            )

        terms = {
            int(value)
            for value in re.findall(
                r"\b(\d+)[\s-]+months?\b",
                question,
                flags=re.IGNORECASE,
            )
        }

        terms.update(
            int(value) * 12
            for value in re.findall(
                r"\b(\d+)[\s-]+years?\b",
                question,
                flags=re.IGNORECASE,
            )
        )

        if len(terms) != 1:
            return Answer(
                text="Please specify one personal-loan term "
                     "in months or years.",
                confident=False,
            )

        term = next(iter(terms))

        loan_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/loans/personal-loans"
                )
            ),
            None,
        )

        if loan_page is None:
            return Answer(
                text="I couldn't find the personal-loan "
                     "rate page in this snapshot.",
                confident=False,
            )

        matches = [
            record
            for record in self.extract_personal_loan_rates(
                loan_page.markdown
            )
            if record["term_months"] == term
        ]

        if not matches:
            return Answer(
                text="I couldn't confirm a published APR "
                     "for that personal-loan term. "
                     "Please contact Dupaco.",
                confident=False,
            )

        aprs = {record["apr"] for record in matches}

        if len(aprs) != 1:
            return Answer(
                text="The matching personal-loan rows disagree "
                     "about the APR. Please contact Dupaco.",
                confident=False,
            )

        apr = next(iter(aprs))

        return Answer(
            text=(
                f"The advertised APR for a {term}-month "
                f"personal loan is as low as {apr}, "
                "subject to approval and published conditions."
            ),
            sources=[
                Source(
                    url=loan_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n".join(
                        record["quote"] for record in matches
                    ),
                )
            ],
            confident=True,
        )

    def parse_balance_range(self, question):
        money = (
            r"\$\s*(\d[\d,]*(?:\.\d{1,2})?)"
            r"(?![\w,]|\.\d)"
        )

        # Additional amounts make the request ambiguous.
        if len(re.findall(money, question)) != 2:
            return None

        patterns = [
            rf"\bbetween\s+{money}\s+and\s+{money}",
            rf"\bfrom\s+{money}\s+to\s+{money}",
            rf"{money}\s*[–—-]\s*{money}",
        ]

        for pattern in patterns:
            match = re.search(
                pattern,
                question,
                flags=re.IGNORECASE,
            )

            if match:
                return (
                    Decimal(match.group(1).replace(",", "")),
                    Decimal(match.group(2).replace(",", "")),
                )

        return None
    def answer_routing_number(self, snapshot):
        contact_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/contact")
            ),
            None,
        )

        if contact_page is None:
            return Answer(
                text="I couldn't confirm Dupaco's routing "
                     "number from this snapshot.",
                confident=False,
            )

        matches = list(re.finditer(
            r"^\*\*Routing Number:\*\*\s*(\d{9})\s*$",
            contact_page.markdown,
            flags=re.MULTILINE | re.IGNORECASE,
        ))

        numbers = {
            match.group(1) for match in matches
        }

        if len(numbers) != 1:
            return Answer(
                text="I couldn't identify one unambiguous "
                     "routing number on Dupaco's contact page.",
                confident=False,
            )

        number = next(iter(numbers))

        return Answer(
            text=f"Dupaco's routing number is {number}.",
            sources=[
                Source(
                    url=contact_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=matches[0].group(0).strip(),
                )
            ],
            confident=True,
        )

    def answer_student_loans(self, snapshot, question):
        student_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/loans/student-loans"
                )
            ),
            None,
        )

        if student_page is None:
            return Answer(
                text="I couldn't confirm student-loan options "
                     "from this snapshot.",
                confident=False,
            )

        if re.search(
            r"\b(apr|rates?|interest)\b",
            question,
            flags=re.IGNORECASE,
        ):
            return Answer(
                text="I couldn't confirm a numeric student-loan "
                     "APR from this snapshot's student-loan page. "
                     "Please contact Dupaco or its student-loan "
                     "partner for applicable rates.",
                sources=[
                    Source(
                        url=student_page.url,
                        snapshot_id=snapshot.snapshot_id,
                    )
                ],
                confident=False,
            )

        wanted_headings = {
            "flexible repayment",
            "keep more money",
            "is a private student loan right for you?",
        }

        if re.search(
            r"\b(refinance|refinancing)\b",
            question,
            flags=re.IGNORECASE,
        ):
            wanted_headings.add("student debt refinance")

        selected_sections = [
            section
            for section in self.extract_sections(
                student_page.markdown
            )
            if section["heading"].lower() in wanted_headings
        ]

        if not selected_sections:
            return Answer(
                text="I couldn't identify supported student-loan "
                     "features in this snapshot.",
                confident=False,
            )

        lines = [
            "Dupaco offers student loans for college funding "
            "and student-loan refinancing."
        ]

        for section in selected_sections:
            text = "\n".join(
                line
                for line in section["text"].splitlines()
                if not line.lstrip().startswith("![")
            ).strip()

            lines.append(
                f"{section['heading']}:\n{text}"
            )

        return Answer(
            text="\n\n".join(lines),
            sources=[
                Source(
                    url=student_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote="\n\n".join(
                        section["quote"]
                        for section in selected_sections
                    ),
                )
            ],
            confident=True,
        )

    def answer_mobile_wallet_support(self, snapshot, question):
        page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/online-and-mobile-banking/mobile-payments"
                )
                and "/connect/" not in page.url
            ),
            None,
        )

        if page is None:
            return Answer(
                text="I couldn't find mobile-wallet guidance "
                     "in this snapshot.",
                confident=False,
            )

        def mentions(pattern):
            return bool(re.search(
                pattern,
                question,
                flags=re.IGNORECASE,
            ))

        # Choose the requested service intent before selecting evidence.
        if (
            mentions(r"\b(lost|lose|stolen|missing)\b")
            and mentions(r"\b(phone|device)\b")
        ):
            faq_pattern = r"What happens if I lose my phone"

        elif mentions(r"\b(fees?|costs?|charges?|free)\b"):
            faq_pattern = r"Will mobile payments cost me extra"

        elif mentions(
            r"\b(add|compatible|supported|supports?|both)\b"
            r"|\bwhich\b.*\bwallets?\b"
        ):
            faq_pattern = (
                r"Can I use both my debit and credit card "
                r"in my mobile wallet"
            )

        else:
            return Answer(
                text="I couldn't confirm guidance for that "
                     "specific mobile-wallet question. "
                     "Please contact Dupaco.",
                confident=False,
            )

        # Exclude related-article recommendations.
        body = re.split(
            r"^##\s+Handpicked for You",
            page.markdown,
            maxsplit=1,
            flags=re.MULTILINE | re.IGNORECASE,
        )[0]

        paragraphs = [
            paragraph.strip()
            for paragraph in body.split("\n\n")
            if paragraph.strip()
        ]

        for index, paragraph in enumerate(paragraphs):
            if not paragraph.startswith("- ["):
                continue

            if not re.search(
                faq_pattern,
                paragraph,
                flags=re.IGNORECASE,
            ):
                continue

            if index + 1 >= len(paragraphs):
                break

            evidence = paragraphs[index + 1]

            if evidence.startswith(("#", "- [", "![", "✕")):
                break

            return Answer(
                text=evidence,
                sources=[
                    Source(
                        url=page.url,
                        snapshot_id=snapshot.snapshot_id,
                        quote=evidence,
                    )
                ],
                confident=True,
            )

        return Answer(
            text="I couldn't locate the relevant mobile-wallet "
                 "FAQ answer in this snapshot.",
            confident=False,
        )

    def extract_checking_offer_rates(self, markdown, account_names):
        names = {
            name.lower(): name
            for name in account_names
        }

        records = []
        pending = []
        account = None
        in_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text:
                continue

            label = text.strip("#* ").lower()

            if label in names:
                account = names[label]
                in_table = False
                pending = []
                continue

            if not text.startswith("|"):
                date_match = re.search(
                    r"Rates are effective as of "
                    r"(\d{2}/\d{2}/\d{4})",
                    text,
                    flags=re.IGNORECASE,
                )

                if date_match and pending:
                    try:
                        effective_on = datetime.strptime(
                            date_match.group(1),
                            "%m/%d/%Y",
                        ).date().isoformat()
                    except ValueError:
                        effective_on = None

                    for record in pending:
                        record["effective_on"] = effective_on

                    pending = []

                in_table = False
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 5
                and cells[0].lower() == "balance"
                and "dividend" in cells[1].lower()
                and "apy" in cells[2].lower()
            ):
                in_table = account is not None
                pending = []
                continue

            if not in_table or len(cells) != 5:
                continue

            dividend = re.search(r"(\d+(?:\.\d+)?)%", cells[1])
            apy = re.search(r"(\d+(?:\.\d+)?)%", cells[2])

            if not dividend or not apy:
                continue

            record = {
                "account": account,
                "balance_tier": cells[0],
                "dividend_rate": dividend.group(1) + "%",
                "apy": apy.group(1) + "%",
                "effective_on": None,
                "quote": text,
            }

            records.append(record)
            pending.append(record)

        return records
    def effective_date_for_row(self, markdown, quote):
        lines = markdown.splitlines()
        dates = set()

        for index, line in enumerate(lines):
            if line.strip() != quote.strip():
                continue

            effective_on = None

            for following in lines[index + 1:]:
                text = following.strip()

                if not text or text.startswith("|"):
                    continue

                match = re.search(
                    r"Rates are effective as of "
                    r"(\d{2}/\d{2}/\d{4})",
                    text,
                    flags=re.IGNORECASE,
                )

                if match:
                    try:
                        effective_on = datetime.strptime(
                            match.group(1),
                            "%m/%d/%Y",
                        ).date().isoformat()
                    except ValueError:
                        pass

                break

            dates.add(effective_on)

        if len(dates) == 1 and None not in dates:
            return next(iter(dates))

        return None
    def find_checking_offer_conflicts(self, snapshot):
        product_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/checking-accounts"
                )
            ),
            None,
        )

        offer_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/checking-offer-lp"
                )
            ),
            None,
        )

        if product_page is None or offer_page is None:
            return []

        product_rates = self.extract_deposit_rates(
            product_page.markdown
        )

        account_names = {
            record["account"] for record in product_rates
        }

        offer_rates = self.extract_checking_offer_rates(
            offer_page.markdown,
            account_names,
        )

        def tier_key(record):
            account = " ".join(
                record["account"].lower().split()
            )

            tier = record["balance_tier"]
            tier = tier.replace("–", "-").replace("—", "-")
            tier = re.sub(r"[\s,$]", "", tier)

            return account, tier

        conflicts = []

        for offer in offer_rates:
            matching = [
                record
                for record in product_rates
                if tier_key(record) == tier_key(offer)
            ]

            if not matching:
                continue

            product_values = {
                record["apy"] for record in matching
            }

            values = product_values | {offer["apy"]}

            if len(values) < 2:
                continue

            product_dates = {
                self.effective_date_for_row(
                    product_page.markdown,
                    record["quote"],
                )
                for record in matching
            }

            product_date = (
                next(iter(product_dates))
                if len(product_dates) == 1
                and None not in product_dates
                else None
            )

            offer_date = offer["effective_on"]

            can_resolve = (
                len(product_values) == 1
                and product_date is not None
                and offer_date is not None
                and offer_date < product_date <= snapshot.taken_on
            )

            resolution = (
                next(iter(product_values))
                if can_resolve else None
            )

            reason = (
                f"The same account and balance tier have "
                f"different APYs in this snapshot. The product "
                f"table is effective {product_date}; the offer "
                f"table retains the older {offer_date} rate."
                if can_resolve else
                "The same account and balance tier have "
                "different APYs. The extracted dates and values "
                "do not establish an unambiguous resolution."
            )

            conflicts.append(
                Conflict(
                    topic=(
                        f"{offer['account']} APY, balance tier "
                        f"{matching[0]['balance_tier']}"
                    ),
                    values=sorted(
                        values,
                        key=lambda value: Decimal(
                            value.rstrip("%")
                        ),
                    ),
                    sources=[
                        Source(
                            url=product_page.url,
                            snapshot_id=snapshot.snapshot_id,
                            quote=record["quote"],
                        )
                        for record in matching
                    ] + [
                        Source(
                            url=offer_page.url,
                            snapshot_id=snapshot.snapshot_id,
                            quote=offer["quote"],
                        )
                    ],
                    resolution=resolution,
                    reason=reason,
                )
            )

        return conflicts

    def find_mortgage_conflicts(self, snapshot):
        product_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/loans/home-loans"
                )
            ),
            None,
        )

        guidance_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/homebuying-guidance"
                )
            ),
            None,
        )

        if product_page is None or guidance_page is None:
            return []

        product_rates = self.extract_mortgage_rates(
            product_page.markdown
        )

        guidance_rates = self.extract_mortgage_rates(
            guidance_page.markdown
        )

        def program_key(record):
            program = record["program"].lower()
            program = program.replace(",", "")
            program = program.replace("–", "-").replace("—", "-")
            program = re.sub(r"\s+", " ", program).strip()

            points_text = record["points"].strip().rstrip("%")

            if not re.fullmatch(
                r"\d+(?:\.\d+)?",
                points_text,
            ):
                return None

            return program, Decimal(points_text)

        def percentage(value):
            return f"{value.normalize():f}%"

        conflicts = []

        for older in guidance_rates:
            key = program_key(older)

            if key is None:
                continue

            matching = [
                record
                for record in product_rates
                if program_key(record) == key
            ]

            if not matching:
                continue

            product_values = {
                Decimal(record["apr"].rstrip("%"))
                for record in matching
            }

            values = product_values | {
                Decimal(older["apr"].rstrip("%"))
            }

            if len(values) < 2:
                continue

            product_dates = {
                self.effective_date_for_row(
                    product_page.markdown,
                    record["quote"],
                )
                for record in matching
            }

            product_date = (
                next(iter(product_dates))
                if len(product_dates) == 1
                and None not in product_dates
                else None
            )

            guidance_date = self.effective_date_for_row(
                guidance_page.markdown,
                older["quote"],
            )

            can_resolve = (
                len(product_values) == 1
                and product_date is not None
                and guidance_date is not None
                and guidance_date < product_date <= snapshot.taken_on
            )

            resolution = (
                percentage(next(iter(product_values)))
                if can_resolve else None
            )

            evidence = {
                (product_page.url, record["quote"])
                for record in matching
            }

            evidence.add((
                guidance_page.url,
                older["quote"],
            ))

            conflicts.append(
                Conflict(
                    topic=(
                        f"Mortgage APR: {matching[0]['program']}, "
                        f"points {key[1]:f}"
                    ),
                    values=[
                        percentage(value)
                        for value in sorted(values)
                    ],
                    sources=[
                        Source(
                            url=url,
                            snapshot_id=snapshot.snapshot_id,
                            quote=quote,
                        )
                        for url, quote in sorted(evidence)
                    ],
                    resolution=resolution,
                    reason=(
                        "The same labelled mortgage program and "
                        "points have different APRs. The product "
                        f"table is effective {product_date}; "
                        "the guidance page retains a table "
                        f"effective {guidance_date}."
                        if can_resolve else
                        "Matching mortgage programs and points "
                        "have different APRs. The extracted "
                        "dates and values do not establish "
                        "an unambiguous resolution."
                    ),
                )
            )

        return conflicts

    def extract_card_rate_tables(
        self,
        markdown,
        card_names,
        customer_type,
    ):
        names = {
            name.lower(): name
            for name in card_names
        }

        records = []
        active_card = None
        in_table = False

        for line in markdown.splitlines():
            text = line.strip()

            if not text:
                continue

            label = text.strip("#* ").lower()

            if not text.startswith("|"):
                in_table = False
                active_card = names.get(label)
                continue

            cells = [
                cell.strip()
                for cell in text.strip("|").split("|")
            ]

            if (
                len(cells) == 2
                and cells[0].lower() == "card type"
                and cells[1].lower() == "apr"
            ):
                in_table = True
                continue

            if not in_table or len(cells) != 2:
                continue

            row_label, apr_text = cells
            normalized_label = row_label.lower()

            card = names.get(normalized_label) or active_card

            if card is None:
                continue

            if "introductory balance transfer" in normalized_label:
                rate_type = "introductory_balance_transfer"
            elif (
                normalized_label == "standard"
                or normalized_label == card.lower()
                or normalized_label == card.lower() + " rate"
            ):
                rate_type = "standard"
            else:
                continue

            match = re.search(
                r"(\d+(?:\.\d+)?)%"
                r"(?:\s*[–—-]\s*(\d+(?:\.\d+)?)%)?",
                apr_text,
            )

            if not match:
                continue

            records.append({
                "card": card,
                "customer_type": customer_type,
                "rate_type": rate_type,
                "apr_min": match.group(1) + "%",
                "apr_max": (
                    match.group(2) or match.group(1)
                ) + "%",
                "quote": text,
            })

        return records

    def find_card_conflicts(self, snapshot):
        product_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith(
                    "/personal/credit-cards"
                )
            ),
            None,
        )

        central_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/rates")
            ),
            None,
        )

        if product_page is None or central_page is None:
            return []

        product_records = self.extract_personal_card_rates(
            product_page.markdown
        )

        central_records = self.extract_card_rate_tables(
            central_page.markdown,
            card_names={
                record["card"] for record in product_records
            },
            customer_type="personal",
        )

        grouped = {}

        for role, page, records in [
            ("product", product_page, product_records),
            ("central", central_page, central_records),
        ]:
            for record in records:
                key = (
                    " ".join(record["card"].lower().split()),
                    record["customer_type"],
                    record["rate_type"],
                )

                grouped.setdefault(key, []).append({
                    **record,
                    "role": role,
                    "url": page.url,
                })

        def format_apr(bounds):
            lower, upper = bounds
            lower_text = f"{lower.normalize():f}%"
            upper_text = f"{upper.normalize():f}%"

            if lower == upper:
                return lower_text

            return f"{lower_text}–{upper_text}"

        conflicts = []

        for key, records in sorted(grouped.items()):
            roles = {
                record["role"] for record in records
            }

            if roles != {"product", "central"}:
                continue

            ranges = {
                (
                    Decimal(record["apr_min"].rstrip("%")),
                    Decimal(record["apr_max"].rstrip("%")),
                )
                for record in records
            }

            if len(ranges) < 2:
                continue

            evidence = {
                (record["url"], record["quote"])
                for record in records
            }

            conflicts.append(
                Conflict(
                    topic=(
                        f"{records[0]['card']} "
                        f"{key[1]} {key[2]} APR range"
                    ),
                    values=[
                        format_apr(bounds)
                        for bounds in sorted(ranges)
                    ],
                    sources=[
                        Source(
                            url=url,
                            snapshot_id=snapshot.snapshot_id,
                            quote=quote,
                        )
                        for url, quote in sorted(evidence)
                    ],
                    resolution=None,
                    reason=(
                        "The product and central rate pages "
                        "disagree for the same card, customer "
                        "type, and rate type. No verified "
                        "precedence rule resolves the difference."
                    ),
                )
            )

        return conflicts

    def named_cards_in_question(self, question, records):
        def normalize(text):
            return " ".join(
                re.findall(r"[a-z0-9]+", text.lower())
            )

        text = normalize(question)
        mentions = []

        for card in sorted({
            record["card"] for record in records
        }):
            pattern = (
                r"\b" + re.escape(normalize(card)) + r"\b"
            )

            for match in re.finditer(pattern, text):
                mentions.append((
                    match.start(),
                    match.end(),
                    card,
                ))

        selected = set()

        for start, end, card in mentions:
            inside_longer_name = any(
                other_start <= start
                and other_end >= end
                and other_end - other_start > end - start
                for other_start, other_end, _ in mentions
            )

            if not inside_longer_name:
                selected.add(card)

        return selected

    def answer_branch_locator(self, snapshot):
        contact_page = next(
            (
                page
                for page in snapshot.pages
                if page.url.rstrip("/").endswith("/contact")
            ),
            None,
        )

        if contact_page is None:
            return Answer(
                text="I couldn't confirm the branch and ATM "
                     "locator link in this snapshot.",
                confident=False,
            )

        links = re.findall(
            r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
            contact_page.markdown,
        )

        locator_links = {}

        for label, url in links:
            if not re.search(
                r"\b(branch(?:es)?|atms?|locations?|locator)\b",
                label,
                flags=re.IGNORECASE,
            ):
                continue

            if not url.startswith(
                contact_page.url.rstrip("/") + "#"
            ):
                continue

            fragment = url.split("#", 1)[1]

            if not re.search(
                r"locator|location",
                fragment,
                flags=re.IGNORECASE,
            ):
                continue

            locator_links[url] = f"[{label}]({url})"

        if len(locator_links) != 1:
            return Answer(
                text="I couldn't identify one unambiguous "
                     "branch and ATM locator link.",
                confident=False,
            )

        url, supporting_link = next(
            iter(locator_links.items())
        )

        return Answer(
            text=f"Use Dupaco's branch and ATM locator: {url}",
            sources=[
                Source(
                    url=contact_page.url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=supporting_link,
                )
            ],
            confident=True,
        )

    def answer_branch_alternatives(self, snapshot, question):
        question_text = (
            " " + self.normalize_branch_text(question) + " "
        )

        pages_by_url = {
            page.url: page
            for page in snapshot.pages
        }

        evidence = {}

        for event in self.extract_branch_closures(snapshot):
            if not event["branch_name"]:
                continue

            branch_name = self.normalize_branch_text(
                event["branch_name"]
            )

            if f" {branch_name} " not in question_text:
                continue

            page = pages_by_url[event["url"]]

            body = re.split(
                r"^##\s+Handpicked for You",
                page.markdown,
                maxsplit=1,
                flags=re.MULTILINE | re.IGNORECASE,
            )[0]

            for paragraph in body.split("\n\n"):
                normalized = (
                    " "
                    + self.normalize_branch_text(paragraph)
                    + " "
                )

                if f" {branch_name} " not in normalized:
                    continue

                if not re.search(
                    r"\bfull[\s-]+service\s+branches\b",
                    paragraph,
                    flags=re.IGNORECASE,
                ):
                    continue

                if not re.search(
                    r"\b(access|services)\b",
                    paragraph,
                    flags=re.IGNORECASE,
                ):
                    continue

                quote = paragraph.strip()
                evidence[(page.url, quote)] = quote

        if not evidence:
            return Answer(
                text="I couldn't confirm published alternative "
                     "branches for that location.",
                confident=False,
            )

        descriptions = set(evidence.values())

        if len(descriptions) != 1:
            return Answer(
                text="I found differing descriptions of "
                     "alternative branches and couldn't "
                     "resolve them confidently.",
                confident=False,
            )

        description = next(iter(descriptions))

        return Answer(
            text=(
                "Dupaco's closure announcement identifies "
                "these full-service alternatives:\n"
                + description
            ),
            sources=[
                Source(
                    url=url,
                    snapshot_id=snapshot.snapshot_id,
                    quote=quote,
                )
                for url, quote in sorted(evidence)
            ],
            confident=True,
        )

def build():
    return NaiveKnowledge()
