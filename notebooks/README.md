# Analytical notebooks

Run notebooks in numerical order. They are the human-reviewed analysis and cleaning workflow.

1. **01_data_load_and_quality_analysis.ipynb** — connect to raw DuckDB and inspect source tables one at a time. Source values are not modified.
2. **02_data_quality_assessment.ipynb** — profile missing values, duplicates, domains and cross-table consistency.
3. **03_data_cleaning_and_standardisation.ipynb** — apply reviewed Pandas cleaning functions and build/update processed DuckDB.
4. **04_feature_engineering.ipynb** — create analytical features from curated data.
5. **05_exploratory_and_multivariate_analysis.ipynb** — explore relationships and cricket performance patterns.
6. **06_metric_validation_and_findings.ipynb** — validate definitions, edge cases and communicate findings.

Raw DuckDB is the source layer. Cleaning notebooks write to a separate processed DuckDB. Applications read only the processed database. Shared cleaning functions live in src/processing/cleaning.py, so the notebook and incremental processing command apply the same approved rules.
