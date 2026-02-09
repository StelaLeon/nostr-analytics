# DataLake Analytics

A modular Python framework designed to source data from the **Nostr** protocol and **Google BigQuery**, process it through a statistical engine, and sink the results into structured storage.

![img_edited.png](img_edited.png)

## 🚀 Features

- **Multi-Source Ingestion**: Read events from Nostr relays or fetch historical data from BigQuery.
- **Robust Sinks**: Output data to BigQuery (with automated schema validation) or local CSV files.
- **Stats Engine**: Built-in logic using Polars for daily stats aggregation and user activity feature extraction.
- **Pipeline Orchestration**: Decoupled architecture where pipelines coordinate sources and sinks.
- **Nostr Utilities**: Specialized serialization/deserialization helper for `npub` and hex formats.


## 📂 Project Structure

```text
datalake_importer/
├── aggregator/       # Analytical logic and aggregation pipelines
├── core/             # Orchestration (Pipelines) and Base Classes
├── publishers/       # Outbound communication (Bots)
├── readers/          # Sourcing logic (Nostr, BigQuery)
├── sinks/            # Storage destinations (BigQuery, CSV)
└── utils/            # Shared helpers (Config, Logging, SerDes)
```

## 🛠️ SETUP
For now, for simplicity, we ingest data into BQ, however this will might change into a more suitable solution tailored for bitcoin and nostr necessities.
```
gcloud auth login
```

## 🧪 Testing

For the ingestion to be able to work we need to define the sink and the source of our pipeline.
A pre-defined NostrSource is available, along with 2 sinks: CsvSink and BQSink.
The toolings are meant to be used in notebooks, however ensuring the proper testing layer.

Since python's datasets are intended to run in memory, for big data processing I recommend a rock-solid scala fs2 :).

### Scenario 1: Simple ingestion

```jsunicoderegexp
    import asyncio

    nostr_source = NostrSource()
    config = Config("config.json")
    authors = ["7d4a4e87f28e0...abdac20db79560e2bdec853bba8"]
    kinds = [0, 1]

    #for test purposes or CSV exports
    # csv_sink = CsvSink("profiles.csv", config)

    # For ingestion into BQ 
    bq_sink = BigQuerySink("datalake-bucket","nostr_dataset", "nostr_datalake_sampled_vtest", config)
    nostr_profile_csv = NostrPipeline(nostr_source, bq_sink)
    asyncio.run(nostr_profile_csv.run(authors, kinds))
```

### Scenario 2: Visualization

Aggregating features
![demo-grafic.png](demo-grafic.png)

- tbd

```
    import plotly.io as pio
    pio.renderers.default = "browser"

    agg = AggregatorPipeline()
    df = asyncio.run(agg.connect())
    df_daily = agg.get_daily_stats(df)
    df_overall = agg.get_overall_stats(df)
    top_users = df_daily.groupby("pubkey_")["total_messages"].sum().nlargest(500)

    print(f"top users: {len(top_users)}")
    asyncio.run(bq_sink._flush_batch(top_users))

    visual_daily = PreviewPlot()
    overview = OverviewVisualizationPlots()
    user_specific = UserVisualizationPlots()

    fig = visual_daily.daily_preview(df_daily)                           
    fig.show()

    fig = user_specific.create_detailed_plots(df_daily, df_overall)     
    fig = overview.create_dashboard(df_overall)                      
    fig.show()

```
## Repository

**Primary repository:** https://gitlab.com/stelaleon/datalakeimporter

**Mirror (read-only):** https://github.com/stelaleon/datalakeimporter

Please submit issues and contributions to the GitLab repository.

## Development

Depending on your needs
```bash
pip install -e .
pip install -e ".[dev]"
pip install -e ".[notebook]"
pip install -e ".[all]"
```

For commits that are bumping the release version please use as a prefix of your commit message:
    fix: 
    feat: 
    BREAKING CHANGE:

Format and lint code:
```bash
ruff check --fix .
ruff format .
```

Please install the pre-commit hook in order to follow the code standards 
```bash
pip install -e ".[contribute]"
pre-commit install
```bash


This setup gives contributors a clear, standard way to maintain code quality. 
