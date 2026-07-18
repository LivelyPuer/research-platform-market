# HTML dashboard data schema

## Contents

1. Required structure
2. Field rules
3. Product and icon capture
4. Chart eligibility
5. Visual QA

## 1. Required structure

The generator consumes one UTF-8 JSON object with `schema_version: "1.0"`. Copy `assets/report-data-template.json`; do not invent a parallel schema.

The generator strictly parses JSON, rejects duplicate keys and non-finite numbers, and escapes report text. Even so, review data provenance before publishing a report. Icon reads and network fetches are disabled by default. `--embed-icons` enables size-checked inline raster data and public HTTP(S) `icon_url` fetches; use it only after reviewing the URLs and redistribution rights. Local `icon_path` additionally requires `--allow-local-icons`, resolves symlinks, and is confined to the input JSON directory.

Remote icon checks reject credentials, localhost, and non-public resolved addresses, follow at most three validated redirects, and enforce per-icon, count, pixel, and aggregate-size limits. DNS checks cannot eliminate every rebinding race in a general-purpose URL client; process untrusted icon URLs in a network sandbox or leave embedding disabled.

| Key | Type | Purpose |
|---|---|---|
| `meta` | object | Report identity, scope, locale, method |
| `verdict` | object | Decision, score, confidence, sensitivity |
| `kpis` | array | Headline evidence with direct sources |
| `viability` | array | Six weighted platform dimensions |
| `demand_mix` | array | Comparable shares/counts for one declared scope |
| `categories` | array | Category URLs and ranked product/game cards |
| `economics` | array | Fees, payments, acquisition, and entrant implication |
| `opportunities` | array | Validation-priority scores and next tests |
| `risks` | array | Probability, impact, trigger, mitigation |
| `scenarios` | array | Base/upside/downside triggers and actions |
| `unknowns` | array | Material missing evidence and validation action |
| `sources` | array | Direct linked source ledger |
| `limitations` | array | Short methodological caveats |

Required fields:

```json
{
  "meta": {
    "platform": "Platform name",
    "title": "Decision-oriented title",
    "as_of": "2026-07-18T13:30:00+04:00",
    "geography": "Market and surfaces",
    "decision": "Decision this report supports",
    "locale": "ru-RU",
    "ranking_rule": "Exact storefront sort and login/device state",
    "methodology": "Short method and key limitation"
  },
  "verdict": {
    "label": "Live but selective",
    "score": 77,
    "confidence": 0.78,
    "summary": "Evidence-based answer",
    "best_move": "First action",
    "main_risk": "Largest counterargument",
    "sensitivity": [{"name": "Base", "score": 77}]
  }
}
```

All top-level arrays may be empty only when the public data does not exist; explain the absence in `unknowns`.

## 2. Field rules

### KPI

```json
{
  "label": "Monthly audience",
  "value": "68M",
  "numeric": 68,
  "unit": "million people",
  "period": "July 2026 claim",
  "context": "What it proves and does not prove",
  "claim_type": "platform claim",
  "source_url": "https://..."
}
```

`value` is display text; `numeric` is optional and only for calculations using the same unit. Never parse rounded display text into false precision.

### Viability

Use `label`, `score` (`0–5`), `weight` (`0–1`), `confidence` (`0–1`), `evidence`, and optional `source_url`.

### Demand mix

Use `label`, `value`, `unit`, `scope`, and `source_url`. Every row shown in one chart must share the same `unit` and `scope`. Separate annual mix from current rank.

### Opportunity

Use `rank`, `name`, `raw_score`, `adjusted_score`, `confidence`, `status` (`channel strategy`, `product hypothesis`, or `anti-niche`), `why`, `invalidator`, `next_test`, and optional `source_url`.

### Risk and unknown

- Risk: `name`, `probability`, `impact`, `trigger`, `mitigation`, optional `source_url`.
- Unknown: `name`, `why`, `validation`.

### Source

Use `id`, `title`, `url`, `tier`, `period`, `accessed`, `claim_type`, and `caveat`. IDs referenced elsewhere must exist here.

## 3. Product and icon capture

Each category uses:

```json
{
  "surface": "apps",
  "name": "Finance",
  "url": "https://platform.example/category/finance",
  "ranking_rule": "Popularity, signed out, web",
  "captured_at": "2026-07-18T13:30:00+04:00",
  "leaders": []
}
```

Each leader uses:

```json
{
  "rank": 1,
  "name": "Product",
  "url": "https://platform.example/app/product-id",
  "icon_url": "https://cdn.example/icon.webp",
  "publisher": "Verified publisher",
  "rating": 4.7,
  "rating_count": 12345,
  "weekly_downloads": 2500,
  "monthly_downloads": 9200,
  "downloads": "1M+",
  "price": "Free",
  "monetization": ["IAP", "subscription"],
  "updated_at": "2026-07-01",
  "note": "Optional caveat",
  "source_url": "https://platform.example/app/product-id"
}
```

Capture rules:

1. Resolve the product link from a product card or canonical product page, not search-engine guesswork.
2. Capture the icon from the same card/page or official structured payload. Keep its original URL in `icon_url` even when the generator embeds a copy.
3. Verify publisher identity separately before using words such as official, clone, or counterfeit.
4. Preserve displayed bands such as `1M+`; do not turn them into exact counts.
5. Use exact weekly/monthly activity only when the public page exposes it. Label the field as downloads/activity, never users, and record its capture timestamp/source contract in `note` or the source ledger.
6. Use `null`/omission when a field is not public. Never use a category URL as the leader's `url`.
7. Do not embed screenshots as icons. Do not hotlink tracking pixels, avatars from unofficial aggregators, or icons with unclear provenance.
8. Confirm that you have the right to redistribute any icon bytes embedded into a generated HTML report. Icon provenance does not itself grant redistribution rights.

## 4. Chart eligibility

The template renders a chart only with defensible comparable inputs:

- viability: at least two dimensions with numeric scores;
- sensitivity: at least two named scenarios;
- demand mix: at least two rows sharing `unit` and `scope`;
- opportunities: at least two numeric adjusted scores;
- leader demand/quality: at least three leaders with both numeric rating and monthly activity; otherwise fall back to rating-count depth.

The leader chart uses rating against logarithmic rating-count depth. It is not an MAU, download, revenue, or quality ranking. Explain this in the methodology.

## 5. Visual QA

Inspect the generated page at approximately `1440×1000` and `390×844`.

- No horizontal page overflow; tables may scroll inside their container.
- Verdict, best move, biggest risk, and data timestamp are visible without searching.
- Long product/category names wrap without hiding scores or links.
- Category search and surface filters update both cards and visible-count text.
- Every nonempty product, category, KPI, risk, and source URL uses `http` or `https`, opens in a new tab, and has `noopener noreferrer`.
- Missing/broken icons show a readable monogram; no broken-image glyph remains.
- SVG charts have titles/descriptions and remain legible without color alone.
- Print preview keeps headings with content and exposes link destinations where practical.
- The page contains no CDN scripts, remote fonts, analytics, forms, cookies, or network writes.
