# Decision: Data pipeline responsibilities and future refresh strategy

**Status:** Approved architectural direction; implementation is incremental and must follow source/data inspection.  
**Scope:** Current Cricsheet IPL pipeline and future datasets added to this project.

## 1. Decision

Keep ingestion, cleaning/standardisation, curation, and analytical modelling as distinct responsibilities.

- **Ingestion** acquires source files and preserves them in `data/raw/`. It must remain lossless and idempotent.
- **Cleaning and standardisation** apply explicit, documented, repeatable rules to source data. They must not modify the original raw files or raw database.
- **Curation** builds and maintains consistent relational tables in `data/curated/curated_ipl.duckdb`.
- **Analytics** creates question-led, analysis-ready datasets and shared metric definitions from curated data.
- **Applications** such as Streamlit and Tableau consume curated/analytical outputs and do not implement their own competing metric logic.

The same production cleaning and curation rules must be applied to historical data and newly ingested data. A new season must not require a separate, manually improvised cleaning process.

## 2. Responsibilities of existing modules

### `connectors/` and `pipelines/ingestion/ingest.py`

Responsible for source acquisition and raw loading:
- preserve original source files and source metadata;
- preserve complete source JSON and all available fields;
- validate file integrity and source structure without silently dropping information;
- use checksums/schema versions to skip unchanged sources and identify changed sources;
- record ingestion state.

Raw ingestion is not the place for business cleaning, name standardisation, inferred values, or analytical calculations.

### `pipelines/transformation/curate.py`

Keep this as the public orchestration entry point for building/updating the curated database. It should coordinate transformation steps, transactions, and validation rather than become a single file containing every domain-specific cleaning rule.

The current implementation directly reads raw match JSON and builds curated tables. It is a full-build implementation, not yet a complete incremental curation pipeline. Do not assume that it already supports safe incremental updates.

### Future focused transformation modules

Add focused modules only when the actual data and rules justify them. Candidate responsibilities (not a commitment to create all these files now) include:
- match metadata and team/venue standardisation;
- innings and delivery transformations;
- player identity resolution;
- data-quality and reconciliation checks.

A small `cleaning.py` may be reasonable while there are only a few cohesive rules, but it must not become a miscellaneous collection of unrelated transformations. Prefer domain-focused modules or a small package when the logic grows. `curate.py` should call these functions and coordinate their outputs.

### Notebooks

Notebooks remain the workspace for:
- profiling and understanding unfamiliar source data;
- testing candidate cleaning rules;
- investigating anomalies and missing values;
- validating transformation results;
- documenting findings and analytical reasoning.

Once a cleaning rule is understood and approved, production logic that must run again for new data belongs in reusable pipeline modules, not only in notebook cells. Keep the notebook as an explainable record of the investigation and validation.

## 3. Data locations and preservation

Continue using only:
- `data/raw/` for original source files, manifests, and the raw database;
- `data/curated/` for curated databases and approved analysis-ready outputs.

Do not create staging or cleaned data folders/databases. Do not overwrite or clean the raw source archive, extracted JSON, or raw DuckDB.

Use the canonical paths in `src/paths.py`; do not introduce machine-specific paths or duplicate database path definitions.

## 4. Adding a new source or future season

When a new source or season is proposed:

1. Confirm the source, access method, coverage, licence/redistribution terms, update frequency, and available historical data.
2. Acquire and preserve the original source in raw storage.
3. inspect its schema, fields, grain, identifiers, missingness, duplicates, and relationships before defining cleaning rules.
4. Document source-to-curated mappings and each transformation decision.
5. Test rules on a sample and validate counts, keys, relationships, and reconciliations.
6. Implement reusable transformations so both existing and new records follow the same rules.
7. Load or update curated tables transactionally, then validate the resulting tables.
8. Build analytical datasets only after the required questions and metric definitions are agreed.

Do not assume that every future source will have the same structure as Cricsheet. Each source needs its own source-specific inspection and connector/adapter, while shared standards and downstream modelling can be reused where appropriate.

## 5. Incremental refresh strategy (design now, implement after requirements are known)

The intended future refresh behaviour is:

- **New season/new records:** process only the new or affected records where dependencies permit.
- **Corrected source records:** identify changed source records by checksum and rebuild all dependent curated/analytical records for the affected match or season.
- **Transformation or schema logic changes:** run a controlled full rebuild or migration when the change affects historical results.
- **Validation:** compare incremental outputs against a full rebuild on a separate test copy before relying on incremental refresh in production.

Use transactions and preserve stable identifiers. Do not regenerate all dimension keys independently for a partial subset if doing so could change existing keys. Keep a refresh log with source/version information, affected scope, timestamps, row counts, and status when incremental processing is implemented.

This is a design direction, not a claim that the current `curate.py` already implements it. Exact refresh granularity and dependencies must be decided after the relevant source schemas and analytical tables are understood.

## 6. Current implementation sequence

1. Audit the existing raw and curated schemas and their relationships.
2. Profile the actual data and record quality findings.
3. Agree the team analytical questions, grain, and metric definitions.
4. Design and validate the required team-level analytical tables.
5. Implement reusable transformations and data-quality checks in the pipeline.
6. Connect the applications to those validated analytical outputs.
7. Implement and test incremental refresh after the initial outputs are correct.

Do not redesign or rewrite the ingestion pipeline merely to prepare for future incremental refresh. Extend the existing checksum/state mechanisms where they are suitable.

## 7. Non-negotiable safeguards

- Never silently discard source fields, records, optional attributes, or source metadata.
- Never invent cleaning rules or fill missing values without an explicit, documented rationale.
- Preserve source identifiers and lineage so curated values can be traced back to source records.
- Keep transformations deterministic and repeatable.
- Validate row counts, uniqueness, referential integrity, and cricket-specific reconciliations at the appropriate grain.
- Keep shared metric definitions outside Streamlit/Tableau.
- Do not build dashboard charts before the analytical question and calculation are defined.
- Verify repository files and GitHub state after each approved implementation.
