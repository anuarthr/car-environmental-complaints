# CAR Environmental Complaints

[![CI](https://github.com/anuarthr/car-environmental-complaints/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anuarthr/car-environmental-complaints/actions/workflows/ci.yml)
[![Pipeline](https://github.com/anuarthr/car-environmental-complaints/actions/workflows/pipeline.yml/badge.svg?branch=main)](https://github.com/anuarthr/car-environmental-complaints/actions/workflows/pipeline.yml)

**CAR, the environmental authority for the region around Bogotá, Colombia, marks 84% of its
complaints as answered on time. Measured against the legal term, the share is between 41% and
52%.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/on-time-dark.svg">
  <img src="docs/images/on-time-light.svg" alt="Line chart of the complaints answered on time, by half-year of filing from 2009 to 2025. CAR's label stays far above the share answered within the legal term in every half-year.">
</picture>

CAR, the Corporación Autónoma Regional de Cundinamarca, judges each answer by a deadline it
records for that complaint. In every year since 2010 most of those deadlines fall after the legal
term: 15 business days, or 30 while the pandemic decree was in force. The share is a range
because the law lets an authority take up to twice the term if it tells the filer, and the data
does not say when CAR did
([query](transform/analyses/q0_on_time_overall.sql)).

This project loads the 75,240 complaints CAR has published, filed from 2009 to 2025, into
BigQuery, models and tests them with dbt, and answers five questions with queries anyone can
rerun.

**Read next:** [the findings](docs/findings.md) ·
[the dbt docs](https://anuarthr.github.io/car-environmental-complaints/) ·
[the design decisions](docs/adr) · [how to run it](docs/pipeline.md)

## What the data says

| | Question | Answer |
|---|---|---|
| [1](docs/findings.md#1-how-long-does-car-take-to-answer) | How long does CAR take to answer a complaint, and how has that changed since 2009? | The median was 35 business days for complaints filed in the first half of 2025 and 15 in the second. The slowest tenth took more than 200 until 2015; since 2017 that mark has stayed between 45 and 98. |
| [2](docs/findings.md#2-where-does-car-miss-the-legal-term-most-often) | Where does it miss the legal term most often: by regional office, channel, theme or type of filer? | The Tequendama office missed it in 72.1% of its answers, Alto Magdalena in 37.6%. Complaints filed in person missed it more often (67.9%) than those sent by email (52.1%); people and organizations fare alike. |
| [3](docs/findings.md#3-do-partial-answers-inflate-the-on-time-rate) | Do partial answers inflate the on-time rate? | Yes, a lot at first and hardly at all now. Within the same office and year, they added 13 to 17 points to the share CAR marks as on time from 2009 to 2011, when most answers were partial, and 0.3 in 2025. Leaving them out, the share within the legal term drops from 40.9% to 35.1%. |
| [4](docs/findings.md#4-do-the-recorded-deadlines-match-the-legal-term) | Do the recorded deadlines match the legal term of 15 business days? | Mostly not. Many cluster at 41 to 48 business days, by a rule the data does not show. |
| [5](docs/findings.md#5-where-are-complaints-concentrated-and-about-which-resource) | Where are complaints concentrated, and which natural resource do they concern? | Half of the complaints with a known municipality come from 15 of the 105 in the data. Of all complaints, 40.0% concern several resources at once, 16.6% water and 15.2% flora. |

The table, the query and the limits behind each answer are in [the findings](docs/findings.md),
measured on the release CAR published on 2026-11-10.

## How far to trust the figures

- **Only answered complaints are published.** One still open is missing, so the latest months can
  look faster than they were. Why the share jumps in the last half-year of the chart is an open
  question for CAR.
- **The legal term is the general one for a petition.** A complaint under a special procedure may
  have another, and the data does not say which ones do.
- **A partial answer has no second date**, so the data cannot say whether a full one followed.
- **Some records are inconsistent.** 198 answers are dated before the complaint was filed. They
  stay in the tables, a test flags them, and every measure of time leaves them out.
- **15.7% of the complaints have no municipality**, so the places above describe the rest.

## How it works

```mermaid
%%{init: {"flowchart": {"nodeSpacing": 28, "rankSpacing": 32, "wrappingWidth": 240}}}%%
flowchart TB
    source["datos.gov.co<br>CAR complaints,<br>DANE municipality codes"]
    seeds["versioned seeds<br>holidays, lookups"]
    raw["raw, in BigQuery<br>every release as published"]
    staging["staging<br>typed and cleaned"]
    intermediate["intermediate<br>business days, legal terms"]
    marts["marts<br>star schema, summaries"]
    source -- "dlt, new releases only" --> raw
    raw -- "dbt" --> staging --> intermediate --> marts
    seeds --> intermediate & marts
    marts --> queries["analysis queries<br>and findings"]
    marts --> pages["dbt docs<br>on GitHub Pages"]
```

| Workflow | When it runs | What it does |
|---|---|---|
| [CI](.github/workflows/ci.yml) | On each pull request | Lints and tests the code, and builds and tests the models in a dataset of its own |
| [Pipeline](.github/workflows/pipeline.yml) | On Mondays and on demand | Loads a release if there is a new one, then builds and tests the production models |
| [Docs](.github/workflows/docs.yml) | After each successful Pipeline run | Publishes the dbt docs |

The stack is [dlt](https://dlthub.com/), BigQuery, dbt Core and GitHub Actions, with Python 3.12
managed by uv.
[ADR 0001](docs/adr/0001-stack.md) compares each choice with its alternatives.

## Decisions worth a look

- **Releases, not reloads.** CAR replaces its whole dataset each time it publishes, and a new
  release can change complaints from earlier years. The pipeline loads only new releases and
  keeps them all ([ADR 0003](docs/adr/0003-raw-ingestion.md)).
- **A changed source stops the load.** If a column is added or removed, the run fails before it
  downloads a row ([ADR 0003](docs/adr/0003-raw-ingestion.md)).
- **No stored keys.** GitHub Actions gets short-lived Google credentials, and CI checks that the
  identity a pull request receives cannot reach production
  ([ADR 0002](docs/adr/0002-cloud-access.md)).
- **Time counted as the law counts it.** In Colombian business days, from a holiday calendar
  tested against the law, with the term in force on the day each complaint was filed
  ([ADR 0005](docs/adr/0005-business-days-and-legal-terms.md)).
- **Counts in the marts, never rates.** A rate for any period or office divides two totals
  instead of averaging percentages ([ADR 0006](docs/adr/0006-dimensional-model.md)).

## Working with a coding agent

The repository holds the setup its coding agent works under. [CLAUDE.md](CLAUDE.md) gives it the
rules of the project and the known quirks of the data. [.claude/](.claude) adds hooks that format
each edit and run the tests before a turn can end, one skill to profile a source and another to
write a model test first, and a reviewer of dbt changes that has no editing tools.

## Run it

Requires [uv](https://docs.astral.sh/uv/), which installs Python 3.12 and the locked
dependencies. The tests need neither the network nor a Google Cloud account.

```bash
uv sync --locked
uv run pytest
```

Loading the data and building the models do need a Google Cloud project. The steps, and how each
layer works, are in [docs/pipeline.md](docs/pipeline.md).

## Data source and license

- **Quejas Ambientales CAR Cundinamarca**, published by CAR on
  [datos.gov.co](https://www.datos.gov.co/d/5ddb-j9e9) under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The source is anonymized.
- **DIVIPOLA municipality codes**, published by DANE on
  [datos.gov.co](https://www.datos.gov.co/d/gdxc-w37w).

Derived datasets are shared under the same CC BY-SA 4.0 license. The code is under the
[MIT license](LICENSE).
