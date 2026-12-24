# Approach and limitations

This solution uses Python 3.11 and the standard library. It requires
no API keys, paid services, language models, or network access.
Answers use only the supplied website snapshots.

## Snapshot selection and answering

The system retains complete snapshots. Without `as_of`, it selects
the latest snapshot; otherwise, it selects the latest snapshot on or
before the requested date. Requests before the first available
snapshot receive an unavailable-information response.

Explicit intent routing selects product-specific extraction and
answering functions. Structured records preserve relevant qualifiers:
account and customer type, balance tier, loan term, vehicle model
years, mortgage purpose, amount labels, points, and rate type.
APR, APY, dividend rates, standard card APRs, and introductory offers
are kept separate. Responses cite source URLs, snapshot IDs, and
supporting excerpts.

Unsupported requests decline rather than return an arbitrary
word-matched paragraph. Ambiguous qualifiers produce clarification
or explicitly labelled options. Scheduled branch closures are
reported as announcements, not independent confirmation of operating
status. Historical hours retain their publication dates. Volunteer
participation counts retain reporting years; “last year” uses the
requested reference date, or the snapshot date, and missing reporting
years are not silently replaced.

## Conflict detection

The report detects auto-loan disagreements between matching terms
and overlapping model-year ranges, checking APY disagreements between
the product and offer pages, mortgage APR disagreements between
matching program and points labels, and personal-card standard APR
disagreements between product and central rate pages.

Auto-loan product tables take priority over calculators when the
product evidence agrees. Checking and mortgage resolutions require
the corresponding date and value checks. Disagreeing product pages,
or evidence without a supported resolution rule, remain unresolved.

Repeated observations are grouped by topic, competing values, and
resolution, while preserving source snapshots and observation dates.
Different reporting years, product tiers, metrics, and introductory
versus standard rates are not automatically treated as conflicts.

## Validation and coverage

The latest full public evaluation scored 0.9465 on 40 questions,
with zero errors and no stale-trap hits. This public result does not
measure hidden-question performance or separately grade the conflict
report.

Additional checks validate conflict source quotations, deterministic
report output, unsupported terms, unavailable historical snapshots,
and synthetic agreement/disagreement cases.

Coverage is rule-based and intentionally bounded. Business deposit
rates are not supported by the current answering path. Conflict
detection is limited to the implemented families and source formats;
it is not an exhaustive detector of every website contradiction.

Some public scoring expectations require interpretation: the
certificate-list question has no required tokens in the basic
scorer, and certain questions have ambiguous account scope or
relative dates. Answers retain explicit scope and supporting evidence
rather than changing facts solely to match reference wording.