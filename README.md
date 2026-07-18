<p align="center">
  <img src="media/hero.svg" width="100%" alt="Research Platform Market — evidence to entry strategy">
</p>

<p align="center">
  <strong>Turn public platform signals into a sourced market verdict, ranked entry wedges, and a self-contained HTML dashboard.</strong>
</p>

<p align="center">
  <a href="https://github.com/LivelyPuer/research-platform-market/actions/workflows/validate.yml"><img alt="Validation" src="https://img.shields.io/github/actions/workflow/status/LivelyPuer/research-platform-market/validate.yml?branch=main&style=flat-square&label=validation"></a>
  <a href="https://github.com/LivelyPuer/research-platform-market/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LivelyPuer/research-platform-market?style=flat-square&color=7C3AED"></a>
  <img alt="Codex skill" src="https://img.shields.io/badge/Codex-skill-111827?style=flat-square">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Standard library only" src="https://img.shields.io/badge/runtime-stdlib%20only-0F766E?style=flat-square">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-7C3AED?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://livelypuer.github.io/research-platform-market/examples/synthetic-market/dashboard.html"><strong>Live demo</strong></a>
  · <a href="examples/README.md">Prompt gallery</a>
  · <a href="skills/research-platform-market/references/methodology.md">Methodology</a>
</p>

`research-platform-market` is an agent skill for decision-grade research on digital platforms and marketplaces. It keeps facts, platform claims, third-party estimates, and analyst inference visibly separate — then turns the evidence into a practical go-to-market decision.

## What it delivers

| Artifact | Purpose |
|---|---|
| Written report | Verdict, evidence, category map, entry plan, risks, and kill criteria |
| Normalized JSON | Reusable market data, direct sources, leaders, scores, and caveats |
| Offline HTML dashboard | Responsive charts, searchable category cards, embedded icons, and source links |
| Opportunity ranking | Transparent raw and confidence-adjusted validation priorities |

The dashboard has no CDN scripts, remote fonts, analytics, cookies, or network writes. Icon reads and downloads are off by default; reviewed product icons can be fetched explicitly, safety-checked, and embedded as data URIs for offline use.

The repository license covers this skill's code and documentation. It does not grant rights to third-party product icons, storefront content, source material, or reports generated from them. Confirm redistribution rights before embedding third-party assets.

## The research loop

```mermaid
flowchart LR
    A["Define the decision"] --> B["Collect public evidence"]
    B --> C["Reconcile metrics"]
    C --> D["Score viability"]
    D --> E["Map leaders and gaps"]
    E --> F["Rank entry wedges"]
    F --> G["Build report + dashboard"]
    G --> H["Validate or kill"]
```

## See the output

[![Synthetic Atlas Market decision dashboard](media/dashboard-preview.png)](https://livelypuer.github.io/research-platform-market/examples/synthetic-market/dashboard.html)

<p align="center"><sub>Real generated output · synthetic data · responsive, searchable, and self-contained</sub></p>

## Install

Clone the repository and copy the installable skill folder into your Codex skills directory:

```bash
git clone https://github.com/LivelyPuer/research-platform-market.git
mkdir -p ~/.codex/skills
cp -R research-platform-market/skills/research-platform-market ~/.codex/skills/
```

Or ask Codex:

```text
Install the skill from
https://github.com/LivelyPuer/research-platform-market/tree/main/skills/research-platform-market
```

## Quick start

```text
Use $research-platform-market to assess whether the Shopify App Store is an
attractive distribution channel for a small B2B SaaS team. Map the leading
apps in three relevant categories, separate platform-wide evidence from
segment evidence, rank entry wedges, and deliver the report plus the offline
HTML dashboard.
```

The skill infers a reasonable geography and independent-entrant perspective when they are omitted, while making those assumptions explicit.

## English prompt examples

<details>
<summary><strong>1 · App-store niche</strong></summary>

```text
Use $research-platform-market to research the iOS habit-tracker niche in the
United States as of today. Compare subscription positioning, review pain,
update cadence, and discoverability. Recommend one narrow wedge and define
30/60/90-day validation gates.
```

</details>

<details>
<summary><strong>2 · Marketplace seller opportunity</strong></summary>

```text
Use $research-platform-market to evaluate Etsy for a new independent seller
of printable wedding stationery in the UK. Test whether the market is active,
map current leaders and price bands, identify anti-niches, and distinguish
observed demand from unproven whitespace.
```

</details>

<details>
<summary><strong>3 · B2B integration ecosystem</strong></summary>

```text
Use $research-platform-market to analyze the HubSpot App Marketplace for a
five-person integration team. Focus on data-quality and operations workflows,
fees, review gaps, partner distribution, and the fastest validation path.
```

</details>

<details>
<summary><strong>4 · Game platform</strong></summary>

```text
Use $research-platform-market to assess Roblox as a market for a small studio
building cooperative simulation games. Separate platform scale from genre
economics, map comparable experiences, and propose kill criteria before a
full production commitment.
```

</details>

<details>
<summary><strong>5 · Creator platform</strong></summary>

```text
Use $research-platform-market to evaluate Substack for a paid climate-tech
briefing aimed at European operators and investors. Research discovery,
pricing, incumbent depth, platform dependence, and routes to acquire the first
500 subscribers on and off platform.
```

</details>

More prompts and expected deliverables are in [examples/README.md](examples/README.md).

## Included utilities

Set the skill directory once:

```bash
SKILL_DIR="skills/research-platform-market"
```

Rank opportunities from the bundled rubric:

```bash
python3 "$SKILL_DIR/scripts/score_opportunities.py" \
  opportunities.csv \
  --output opportunities-ranked.csv
```

Build and validate the standalone dashboard:

```bash
python3 "$SKILL_DIR/scripts/build_html_report.py" \
  report-data.json \
  market-dashboard.html

python3 "$SKILL_DIR/scripts/validate_html_report.py" \
  market-dashboard.html
```

The utilities use the Python standard library only.

To embed reviewed public raster icons, add `--embed-icons`. Local files also require `--allow-local-icons` and must stay inside the input JSON directory. The generator refuses to overwrite outputs unless `--force` is explicit.

## Synthetic demo

The [synthetic market example](examples/synthetic-market/README.md) includes:

- an English research brief;
- normalized dashboard data;
- scored opportunities;
- a generated standalone HTML dashboard;
- a compact written decision memo.

All companies, metrics, sources, and conclusions in that example are fictional. The demo shows the workflow without presenting invented numbers as real market evidence.

## Evidence discipline

- Preserve measurement definitions, geography, period, and source ownership.
- Never call downloads “users,” devices “people,” GMV “revenue,” or app-plus-web reach “app MAU.”
- Treat storefront order, editorial selection, rating, downloads, and revenue as different ranking concepts.
- Keep platform/channel strategies separate from new-product hypotheses.
- Show confidence independently from the market score.
- Turn missing evidence into a validation action instead of a fabricated estimate.

## Repository layout

```text
.
├── skills/research-platform-market/   # Installable Codex skill
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   ├── assets/
│   ├── references/
│   └── scripts/
├── examples/                          # English prompts and synthetic demo
├── media/                             # Repository presentation assets
├── CONTRIBUTING.md                    # Maintainer workflow and contracts
├── SECURITY.md                        # Network and local-file trust boundaries
└── tools/validate_repository.py       # Zero-dependency release check
```

The installable folder stays focused: no README, changelog, or release metadata is mixed into the skill itself.

## Validate the repository

```bash
python3 tools/validate_repository.py
```

The check validates skill metadata, scans for local paths and generated caches, compiles the Python utilities, reproduces the opportunity ranking, builds the demo dashboard, and runs the HTML validator.

## License

Released under the [MIT License](LICENSE).

Third-party storefront content and icons remain subject to their own licenses and platform terms. See [SECURITY.md](SECURITY.md) before enabling icon downloads.
