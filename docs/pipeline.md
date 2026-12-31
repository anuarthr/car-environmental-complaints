# How the pipeline works and how to run it

## On your machine

Requires [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the locked dependencies.

```bash
uv sync --locked
uv run pytest
uv run ruff format --check . && uv run ruff check .
uv run sqlfluff lint transform
```

Tests run against recorded API responses and a local DuckDB file, so they need neither the
network nor Google Cloud. They also check that the dbt project parses. Linting SQL does need
Google credentials, because sqlfluff's dbt templater opens a BigQuery connection.

## Ingestion

`ingestion/` loads both datasets into BigQuery with dlt. A run checks each dataset's release
timestamp on datos.gov.co and downloads it only when a new release is out. Each release is
appended to the raw layer next to the earlier ones, so a run without a new release loads
nothing. The reasons are in [ADR 0003](adr/0003-raw-ingestion.md).

| Who runs it | Command | Loads into |
|---|---|---|
| You, on a laptop | `uv run python -m ingestion.pipeline` | `dev` |
| The [Pipeline workflow](../.github/workflows/pipeline.yml), on Mondays and on demand, from `main` only | `uv run python -m ingestion.pipeline --dataset raw` | `raw` |

A local run uses your Application Default Credentials (`gcloud auth application-default login`).
To load into your own Google Cloud project, change `project_id` in `.dlt/config.toml`; dlt
creates the dataset if it does not exist.

## Transformation

`transform/` is a dbt project. Staging reads the latest complete release of each source, gives
the columns English names and types, and cleans what profiling found: words that stand for a
missing value become null, yes and no codes become booleans, and stray spaces go. The decisions
are in [ADR 0004](adr/0004-staging.md).

| Who runs it | Command, from `transform/` | Builds into |
|---|---|---|
| You, on a laptop | `uv run dbt build` | `dev` |
| The [CI workflow](../.github/workflows/ci.yml), on each pull request | `uv run dbt build --target ci` | `ci` |
| The Pipeline workflow, after each load | `uv run dbt build --target prod` | `prod` |

Intermediate models count time in Colombian business days, the unit of legal answer terms.
Public holidays come from a versioned seed that `uv run python -m calendar_build` regenerates.
Each complaint gets the business days to its recorded deadline and to its answer, the legal
term for its filing date (30 days while the pandemic decree was in force, 15 otherwise) and
whether it was answered within that term or within its double. The decisions are in
[ADR 0005](adr/0005-business-days-and-legal-terms.md).

Marts follow a star schema. `fct_complaints` holds one row per complaint, described by
`dim_date`, `dim_municipality` and `dim_theme`. Two curated seeds supply what the source lacks:
the DANE code of each municipality name CAR writes, and the natural resource each theme names.
`mart_monthly_compliance` and `mart_municipality_summary` aggregate the fact table, holding
counts so any rate is a ratio of sums. They are meant for a dashboard, which is not built yet.
The decisions are in [ADR 0006](adr/0006-dimensional-model.md).

Every query is capped at 1 GB billed, and a run against `prod` outside GitHub Actions stops
before it starts. Unit tests check the cleaning rules on a few invented rows; data tests check
the real ones. Two tests warn about records CAR dated inconsistently, which staging keeps as
published: in the release of 2026-11-10, 198 answers and 30 deadlines come before their filing
date.

The [dbt docs](https://anuarthr.github.io/car-environmental-complaints/) describe every model,
column and test, and draw the lineage from the sources to the marts. The
[Docs workflow](../.github/workflows/docs.yml) publishes them from `prod` after each pipeline run
([ADR 0007](adr/0007-publish-dbt-docs.md)).

## The figures on the front page

The headline and the chart of the [README](../README.md) come from two queries,
[`q0_on_time_overall.sql`](../transform/analyses/q0_on_time_overall.sql) and
[`q1_answer_time.sql`](../transform/analyses/q1_answer_time.sql). Their output is recorded in
`docs/results/`, so the chart can be drawn without Google Cloud. After a new release, record
both again and redraw it:

```bash
cd transform
uv run dbt --quiet show --select q0_on_time_overall --limit -1 --output json > ../docs/results/q0_on_time_overall.json
uv run dbt --quiet show --select q1_answer_time --limit -1 --output json > ../docs/results/q1_answer_time.json
cd ..
uv run python -m chart_build
```

The tests fail when the chart or the headline stops matching the recorded results, and when a
figure about the data on the front page is not in the [findings](findings.md).
