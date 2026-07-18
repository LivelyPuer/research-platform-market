# Open-data platform research methodology

## Contents

1. Source hierarchy
2. Time and comparability rules
3. Metric dictionary
4. Catalog and chart protocol
5. Viability scoring
6. Opportunity scoring
7. Confidence and contradiction handling
8. Minimum evidence matrix

## 1. Source hierarchy

Use the strongest available source for each claim, not a single hierarchy for the whole report.

| Tier | Source | Best use | Main caveat |
|---|---|---|---|
| A | Law, regulator, audited filing, machine-readable official dataset | obligations, audited totals, formal definitions | may lag the market |
| B | Platform documentation, catalog, console docs, official press release | current rules, features, first-party operational metrics | interested-party framing |
| C | Named measurement firm, reputable business press, research paper | audience comparisons, context, triangulation | methodology or paywall may be incomplete |
| D | Developer case study, forum, reviews, social posts | hypotheses, pain discovery, edge cases | selection bias; never size a market alone |

Label a statement as `fact`, `platform claim`, `third-party estimate`, or `inference`. A repost does not create an independent source family.

## 2. Time and comparability rules

- Use the newest full-period data for structural metrics and a same-day snapshot for dynamic rankings.
- Give publication date, measurement period, and access date. "2025 data published in 2026" is 2025 data.
- Do not compare a monthly active audience with annual unique users.
- Do not infer growth from two values unless definitions, geography, and surfaces match.
- If a material event occurred after the latest annual data, add an explicit post-period event section and scenarios.
- Use exact values only when the source does. Preserve `more than`, bands, and rounded figures.

## 3. Metric dictionary

| Metric | Meaning | Common trap |
|---|---|---|
| MAU | unique active people/accounts in a month under a stated measurement | combined app + web reach presented as app usage |
| Installed devices | devices carrying the software | multiple devices per person; preinstall is not use |
| Downloads | delivery events, often including reinstalls or updates depending on source | called users or active demand |
| Catalog size | currently listed products under a stated rule | inactive, duplicate, regional, or device variants |
| Developers/sellers | registered or active producers | registrations called active supply |
| Transactions | purchase events | transaction count called paying users |
| GMV/GTV | gross payment value | called platform or developer revenue |
| Developer revenue | proceeds credited to producers, definition dependent | gross consumer spend assumed |
| Platform revenue | fees and other platform income | confused with ecosystem revenue |
| Rating | displayed average | high rating with tiny sample treated as quality leader |
| Rank | order under a specific chart | unknown recommendation order called downloads rank |

## 4. Catalog and chart protocol

1. Capture the platform taxonomy from an official category page or API.
2. Separate categories, tags, collections, paid filters, and device surfaces.
3. Choose one declared winner rule. Default to the platform's `most downloaded` or equivalent sort; if unavailable, call the result a storefront order, not a chart.
4. Capture top 3–5 per category and visible metadata. Save the exact URL and timestamp.
5. Check whether entries can belong to multiple categories. Do not sum overlapping category counts or shares.
6. Capture rating leaders separately using a minimum evidence threshold such as 100 ratings; disclose the threshold.
7. Treat editorial badges and featured collections as merchandising signals, not organic demand.
8. For historical leaders, use period-specific releases. Never present a year-end list as today's order.

## 5. Viability scoring

Score each dimension 0–5 using at least one quantitative indicator and one corroborating signal when possible.

| Score | Anchor |
|---:|---|
| 0 | absent or nonfunctional |
| 1 | very weak; isolated evidence |
| 2 | limited; material structural constraints |
| 3 | credible but selective or flat |
| 4 | strong and growing/defensible |
| 5 | exceptional scale, activity, and durability |

Use weights from `SKILL.md`. Score operating resilience down for unresolved ownership, funding, sanctions, reliability, policy, or governance risk. Do not double-count mandated distribution as organic demand.

## 6. Opportunity scoring

Rate 0–5:

- `demand`: observed intensity and frequency;
- `growth`: direction and catalysts;
- `monetization`: willingness and feasible model;
- `distribution_access`: reachable organic/paid/partner routes;
- `gap`: severity of unmet job and differentiation room;
- `execution_fit`: fit to the stated team's assets; use 2.5 if unknown;
- `competition`: incumbent strength and crowding, where 5 is hardest;
- `risk`: platform, regulatory, technical, and dependency risk, where 5 is highest;
- `confidence`: 0–1 evidence confidence.

The script computes a raw 0–100 score using favorable transforms for competition and risk, then calculates `adjusted_score = raw_score × (0.70 + 0.30 × confidence)`. The 70% floor keeps low-confidence ideas visible for validation instead of treating uncertainty as proof of a bad market; confidence can still reduce the comparison score by as much as 30%. Do not hide raw score or confidence, and never describe the adjusted score as a probability of success.

Opportunity evidence rules:

- Separate a proven distribution/channel move from a new-product hypothesis; they do not have the same evidence burden.
- Platform-wide monetization does not prove monetization for a genre or niche, and category download share does not prove growth, retention, or willingness to pay.
- Without segment-level behavioral, transaction, customer-interview, pricing, or acquisition evidence, label the score as an inference and normally cap confidence at `0.60`.
- Put direct URLs or stable source-ledger IDs in the `evidence` field. Unsupported prose is not evidence.
- Present the result as validation priority, not probability of success or market size.

## 7. Confidence and contradiction handling

Confidence guide:

- `0.85–1.00`: current primary data with clear definitions and independent corroboration;
- `0.65–0.84`: good evidence with one meaningful limitation;
- `0.45–0.64`: directional evidence, opaque method, or aging data;
- `<0.45`: hypothesis only.

When sources disagree:

1. compare period, geography, surface, population, rounding, and source owner;
2. retain both if definitions differ;
3. prefer the better-defined measure, not automatically the larger or newer one;
4. state whether the discrepancy changes the decision;
5. never average incomparable figures.

## 8. Minimum evidence matrix

| Question | Minimum public evidence |
|---|---|
| Is it alive? | audience, activity, supply, monetization, distribution, recent operating event |
| Who wins? | current chart snapshot plus period leaderboard or usage evidence |
| Can entrants earn? | payment model, fee/commission, payout eligibility, transaction or case evidence |
| Where is whitespace? | demand signal, incumbent quality/review gap, reach route, economics hypothesis |
| What can break it? | ownership/funding, policy/regulation, platform dependency, technical constraints |

If a row lacks evidence, report the unknown and design a validation step instead of filling it with a guess.
