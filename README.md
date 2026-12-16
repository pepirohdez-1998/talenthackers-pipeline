# talenthackers-pipeline

A hands-on learning project: a small, production-minded **ETL pipeline for tech candidate profiles**, built step by step with Python, SQL and AWS.

The goal is not just to make it work, but to be able to **operate it and explain every design decision** from end to end.

## What this project demonstrates

| Area | What gets built |
|---|---|
| **Python for data** | pandas transformations, reusable functions, tests with `pytest` |
| **SQL** | joins, aggregations, `HAVING`, window functions (deduplication, "latest record per key") |
| **ETL principles** | initial + incremental loads, **idempotency**, error handling, retries, logging |
| **Data lake on AWS** | S3 raw/curated layers, Parquet, Glue catalog, Athena queries |
| **Data quality** | freshness, duplicates and null checks |
| **Applied AI** | a read-only "commercial feasibility" agent with a 20-case evaluation set |

## Scenario

Two sources of candidate profiles overlap (same person, different records). The pipeline must:

1. Load an **initial batch** and then an **incremental batch**.
2. **Deduplicate** by email, always keeping the **most recent** record.
3. Prove that **re-running the same load does not create duplicates** (idempotency).
4. Survive a **faulty input file** and recover the load.
5. Answer business questions, e.g. *how many profiles have Python and AWS, are based in Madrid or remote, and were updated in the last 90 days?*

## Project structure

```
.
├── data/        # local data files (ignored by Git)
├── src/         # pipeline code
├── tests/       # pytest tests
├── requirements.txt
└── README.md
```

## Getting started

```bash
git clone https://github.com/pepirohdez-1998/talenthackers-pipeline.git
cd talenthackers-pipeline
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
pytest
```

## Roadmap

- [ ] **Week 1** – Git, virtual environments, Python (pandas, functions, `pytest`) and SQL basics. Dedup + profile count exercise.
  - [x] Git, virtual environment, Python and pandas, functions and `pytest` (dedup + profile count exercise merged in PR #1)
  - [ ] SQL basics (JOIN, HAVING, window functions)
- [ ] **Week 2** – Local ETL: initial and incremental loads, idempotency, faulty file recovery, logging, retries. Output in Parquet.
- [ ] **Week 3** – Move to AWS: S3 (raw/curated), Glue catalog, Athena, data quality rules (freshness, duplicates, nulls).
- [ ] **Next** – Commercial feasibility agent (read-only SQL) with a 20-case evaluation set; architecture diagram and write-up of design decisions.

## Notes

- All data in this repository is **synthetic**. No real personal data is stored here.
- Never commit credentials or AWS keys. Secrets live in environment variables or a local `.env` file, which is ignored by Git.
