# Atlas Market — synthetic demonstration

This example demonstrates the complete English-language workflow for a fictional B2B app marketplace named **Atlas Market**.

> Every company, metric, source, ranking, and conclusion in this directory is synthetic. The example is for interface and workflow validation only.

## Prompt

```text
Use $research-platform-market to evaluate Atlas Market for a five-person team
building workflow tools for field-service companies in North America. Test
whether the platform is active, map leaders in operations, analytics, and
customer support, compare monetization, rank entry wedges, and define a
90-day validation plan. Deliver a written report, normalized JSON, opportunity
ranking, and an offline HTML dashboard.
```

## Included artifacts

| File | Role |
|---|---|
| [report.md](report.md) | Compact decision memo |
| [report-data.json](report-data.json) | Normalized dashboard data |
| [opportunities.csv](opportunities.csv) | Transparent scoring inputs |
| [opportunities-ranked.csv](opportunities-ranked.csv) | Reproducible ranking output |
| [dashboard.html](dashboard.html) | Self-contained generated dashboard |

## Rebuild

From the repository root:

```bash
SKILL_DIR="skills/research-platform-market"

python3 "$SKILL_DIR/scripts/score_opportunities.py" \
  examples/synthetic-market/opportunities.csv \
  --output examples/synthetic-market/opportunities-ranked.csv \
  --force

python3 "$SKILL_DIR/scripts/build_html_report.py" \
  examples/synthetic-market/report-data.json \
  examples/synthetic-market/dashboard.html \
  --no-embed-icons \
  --force

python3 "$SKILL_DIR/scripts/validate_html_report.py" \
  examples/synthetic-market/dashboard.html \
  --expect-categories 3 \
  --expect-leaders 9
```

No icon URLs are included, so the dashboard intentionally demonstrates deterministic monogram fallbacks.
