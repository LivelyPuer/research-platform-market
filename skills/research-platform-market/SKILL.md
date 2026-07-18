---
name: research-platform-market
description: Research a current digital platform or marketplace with public evidence and deliver a decision-grade written report plus a self-contained HTML dashboard. Use for platform or category viability, storefront ranking snapshots under an explicit ranking rule, competitor and seller/developer ecosystem analysis, monetization and distribution research, evidence-backed opportunity prioritization, whitespace hypotheses, market-entry recommendations, and leader cards with icons and direct links. Do not use for general company research, offline markets, or requests with no platform or marketplace in scope.
---

# Research a Platform Market

Produce a decision-grade, time-stamped market report from public evidence. Separate observed facts, platform claims, third-party estimates, and analyst inference.

## Start

1. Restate the decision to support, target platform, geography, actor type, and `as of` date.
2. If geography or actor type is absent, infer the platform's core market and analyze from the perspective of a new independent entrant. State the assumption; do not pause unless it would materially change the work.
3. Create a research plan covering catalog, demand, monetization, distribution, competition, operating momentum, risks, and entry opportunities.
4. Browse whenever facts may have changed. Prefer official primary pages for rules and product facts, but treat owner-published market numbers as interested-party claims.
5. Respect robots.txt, published platform terms, and reasonable rate limits. Never bypass authentication, anti-bot controls, or access restrictions.

## Collect Evidence

Use the source hierarchy and metric definitions in [references/methodology.md](references/methodology.md). Read that file before scoring viability or opportunities.

Maintain a source ledger with: claim, value, unit, period, geography, audience definition, source owner, URL, publication date, access date, source tier, and caveat. Every decisive number must be traceable to a direct URL.

For dynamic catalogs and charts, record:

- exact URL, locale, login state, sort, filter, device surface, and timestamp;
- whether rank means downloads, revenue, rating, editorial choice, or an unknown recommendation order;
- top 3–5 entries per mutually exclusive category, with displayed rating/count/download band when available;
- the direct product/game URL, icon URL, publisher, monetization/price, and last-update date when publicly visible; never substitute a category URL for a missing product URL;
- a warning when personalization, anti-bot controls, missing history, or opaque ranking limits reproducibility.

Do not call cumulative downloads "users", device installations "people", GMV "revenue", or combined web-plus-app reach "app MAU". Reconcile conflicting figures by definition and period before choosing one.

## Analyze

### Test whether the market is alive

Score the six viability dimensions from 0 to 5 and show the evidence behind each:

- audience scale and reach — 20%;
- active demand and usage — 15%;
- monetization and willingness to pay — 20%;
- catalog and producer ecosystem — 15%;
- distribution and strategic support — 15%;
- operating resilience and momentum — 15%.

Convert the weighted average to 0–100. Report confidence separately; weak evidence must not silently become a low market score.

If active demand or monetization relies mainly on cumulative totals, relative growth, or platform-authored claims without DAU, retention, GMV, payers, or ARPU, do not score those dimensions above 3.5 without a clearly stated reason. Show a conservative/base/optimistic sensitivity range when two or more decisive dimensions have opaque definitions.

Interpretation: `80–100` strong/live, `65–79` live but selective, `50–64` viable niche or transition, `35–49` weak/speculative, `<35` structurally unattractive. A platform-wide score never substitutes for segment economics.

### Map winners and whitespace

Use at least three lenses:

1. **Demand:** rank, downloads, active audience, search or transaction share.
2. **Quality:** rating with rating count, review themes, update cadence, reliability.
3. **Economics:** price, IAP/subscription/ad support, transaction intensity, commission, acquisition routes.

Distinguish high demand from a good entry opportunity. An attractive wedge combines demand, monetization, a visible user/job gap, reachable distribution, and manageable incumbency.

Create `opportunities.csv` from [assets/opportunity-input-template.csv](assets/opportunity-input-template.csv). Score each factor 0–5, set confidence 0–1, and run:

```bash
SKILL_ROOT="<directory containing this SKILL.md>"
python3 "$SKILL_ROOT/scripts/score_opportunities.py" opportunities.csv --output opportunities-ranked.csv
```

Treat the result as a comparison aid, not false precision. Explain the two largest score drivers and the main invalidating assumption for every recommended wedge.

Separate **platform/channel strategies** supported by platform-level evidence (for example, adding an existing product to another store) from **new-product hypotheses** that require segment-level demand, willingness-to-pay, retention, and acquisition evidence. Never present the latter as proven whitespace. If evidence only establishes a broad category or the whole platform, label the segment score as inference, normally keep confidence at or below 0.60, and make customer discovery or a paid smoke test the next action. Put direct URLs or source-ledger IDs in each opportunity's `evidence` field.

## Recommend Entry

Give an explicit answer to both questions:

- **Is the market alive?** State the verdict, score, confidence, and strongest counterargument.
- **Where to hit?** Rank 3–5 wedges and identify anti-niches to avoid.

For the top wedge, specify target user, painful job, minimum product, monetization, acquisition route inside and outside the platform, required integration, success thresholds, kill criteria, and a 30/60/90-day validation plan. Prefer a narrow test over a broad clone of the category leader.

Include base, upside, and downside scenarios when ownership, regulation, sanctions, distribution policy, or data quality could change the decision.

## Build the visual report

Read [references/html-report-schema.md](references/html-report-schema.md) before preparing the dashboard data.

1. Copy [assets/report-data-template.json](assets/report-data-template.json) to `<platform>-market-research-YYYY-MM-DD.json` and populate only evidenced fields. Use `null` or omit optional fields instead of inventing values.
2. Include direct product links and icon URLs for every captured leader when available. Keep the category URL separately. If an icon or product URL cannot be verified, leave it blank so the dashboard shows an explicit fallback.
3. Include viability dimensions, sensitivity cases, demand mix, opportunity scores, risks, unknowns, and the source ledger. These drive the charts and decision panels.
4. Resolve every bundled path relative to the directory containing this `SKILL.md`; do not assume the user's working directory is the skill root. Generate the dashboard with no CDN or external JavaScript dependency:

```bash
SKILL_ROOT="<directory containing this SKILL.md>"
python3 "$SKILL_ROOT/scripts/build_html_report.py" \
  <platform>-market-research-YYYY-MM-DD.json \
  <platform>-market-research-YYYY-MM-DD.html
python3 "$SKILL_ROOT/scripts/validate_html_report.py" \
  <platform>-market-research-YYYY-MM-DD.html
```

Icon reads and downloads are disabled by default, producing deterministic monogram fallbacks. Only after reviewing icon provenance, redistribution rights, and URLs may you rerun with `--embed-icons`; it downloads safety-checked public raster icons and stores them as data URIs. Local `icon_path` files additionally require `--allow-local-icons` and must remain inside the input JSON directory. A failed, unavailable, SVG, oversized, or invalid icon must fall back to a generated monogram; do not fail the whole report. Keep the original direct product link clickable.

The HTML must contain:

- verdict, score, confidence, sensitivity, and top decision;
- KPI cards with source links and claim-type labels;
- viability, demand-mix, opportunity, and leader quality/depth charts when data supports them;
- searchable/filterable category cards with top leaders, icons, ratings, rating counts, download bands, publisher, price/monetization, update date, and direct links;
- risks, unknowns, methodology, and a linked source ledger;
- responsive and print styles, keyboard-usable controls, alt text, and no third-party trackers.

Open the generated HTML in a real browser and inspect desktop and narrow-mobile screenshots. Verify that charts render, long names wrap, filters work, every available product/category/source link is clickable, icon fallbacks are clean, and no content requires network access except links the reader chooses to open.

## Deliver

Copy [assets/report-template.md](assets/report-template.md) and adapt it. Write in the user's language. Lead with the verdict and decisions, then evidence. Keep chart snapshots separate from annual leaderboards and label all dates. Deliver the Markdown report, dashboard JSON, and generated HTML together.

Minimum quality gate:

- scope and `as of` timestamp are explicit;
- categories are complete or omissions are named;
- current leaders use a declared ranking definition;
- every available leader has a separate category URL, direct product URL, and icon provenance;
- at least two independent source families support the market verdict;
- owner claims are labeled;
- opportunity ranking distinguishes channel strategies from product hypotheses and includes confidence and kill criteria;
- any score built from opaque platform claims includes a sensitivity range;
- material limitations and unknowns are visible near the affected conclusion;
- direct source links appear near claims and in a source ledger;
- HTML opens without console errors, charts and filters work, and external code/tracker dependencies are absent;
- icon embedding statistics and missing product links are reported by the generator and reviewed;
- no invented TAM, revenue, rank, or download precision.

Save artifacts as `<platform>-market-research-YYYY-MM-DD.md`, `.json`, and `.html` unless the user requests another format.
