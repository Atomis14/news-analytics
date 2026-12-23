# Databricks notebook index

The original Kontrast HTML files in S3 are the Bronze archive. The curated article dataset is `` `news-analytics`.silver.articles ``. Files that cannot enter Silver are recorded with a reason in `` `news-analytics`.ops.article_ingestion_issues ``. [parse_article.py](parse_article.py) contains the shared HTML parser and Silver acceptance rule; headline and body text may be empty for articles in the Cartoons, Video, or Best of Twitter categories. The folders below group notebooks by when they are used; their names describe their purpose rather than a single execution sequence.

Notebooks that use the parser locate it through the Git checkout's repository root. Run them from a Databricks Git folder or a Git provider Job so that the repository is available on Python's import path.

## Publisher migration

Pause the job and wait for active runs to finish before deploying the new notebooks. Run [migrate_multi_publisher](maintenance/migrate_multi_publisher.ipynb) in order against the existing Silver and ops tables. Review any unexpected paths before assigning a publisher. Compare row counts and check article ID uniqueness, then run ingestion, audit and Gold manually before resuming the schedule.

[Publisher settings](publishers.py) map the `publisher_id` widget (default `kontrast`) to its archive and checkpoint. Kontrast keeps its existing checkpoint. Register each future publisher in `silver.publishers`, configure a separate archive and checkpoint, and implement its parser before enabling it. Run ingestion and checkpoint comparison for each publisher. Silver validation and Gold reporting cover all publishers.

The article ID is SHA-256 of `publisher_id|canonical_url`. Daily and retry merges retain the first Silver ingestion time, including unknown historical timestamps. The issues table records the publisher even when parsing fails.

## Routine Job

The intended Job order is **ingest → audit → Gold refresh**. The audit should depend on ingestion, and the Gold refresh should depend on a successful audit; check the Job configuration in Databricks before assuming these dependencies are active. For Git provider notebook tasks, use repository-relative paths `databricks/jobs/ingest_silver_articles.ipynb`, `databricks/jobs/audit_article_ingestion.ipynb`, and `databricks/jobs/build_gold_yearly_category_metrics.ipynb`.

| Notebook | Purpose | Data effect |
| --- | --- | --- |
| [ingest_silver_articles.ipynb](jobs/ingest_silver_articles.ipynb) | Auto Loader processes newly archived HTML using its checkpoint, records excluded files, and merges accepted articles by article ID. | Writes Silver and the ops issue table. |
| [audit_article_ingestion.ipynb](jobs/audit_article_ingestion.ipynb) | Compares tracked files with Silver sources and checks for duplicate IDs, unknown publishers, duplicate URLs within each publisher, invalid Silver rows, and unresolved rejected files. | Read-only; fails the Job when a quality check fails. |
| [build_gold_yearly_category_metrics.ipynb](jobs/build_gold_yearly_category_metrics.ipynb) | Rebuilds annual category counts per publisher and their share of that publisher’s dated Silver articles for the year after the audit succeeds. Multi-category articles count in each category. | Replaces the managed Gold Delta table. |

## Manual maintenance

| Notebook | When to use it | Data effect |
| --- | --- | --- |
| [retry_article_issues.ipynb](maintenance/retry_article_issues.ipynb) | After improving the parser, retry unresolved files from their original S3 paths. Auto Loader will not revisit checkpointed files on its own. | Merges newly accepted articles and marks their issue records resolved. |

## Investigations

| Notebook | Purpose | Data effect |
| --- | --- | --- |
| [profile_empty_bodies.ipynb](investigations/profile_empty_bodies.ipynb) | Groups HTML layouts behind empty bodies so parser rules can be improved. | Read-only. |
| [upsert_one_article.ipynb](investigations/upsert_one_article.ipynb) | Manually inspect and insert one archived article. This older diagnostic does not apply the production acceptance rule. | May insert one Silver row. |

## Archive

These notebooks document one-time setup, migration, and historical repair work. Their write cells should be reviewed before any rerun.

| Notebook | Purpose | Data effect |
| --- | --- | --- |
| [initial_silver_backfill.ipynb](archive/initial_silver_backfill.ipynb) | Explore the archive and create the first Silver Delta table. The table already exists. | One-time table creation; do not rerun against the existing table. |
| [backfill_normalized_authors.ipynb](archive/backfill_normalized_authors.ipynb) | Populate the derived normalized author array for existing Silver articles while preserving publisher author values. | One-time Silver schema and data update. |
| [reconcile_existing_silver_articles.ipynb](archive/reconcile_existing_silver_articles.ipynb) | Once, to apply the current Silver acceptance rule to rows saved before the rule existed. Review the first cell's list before running the recording and removal cells. | Records issues, then removes reviewed rows from Silver; article and dashboard counts can fall. |
| [repair_empty_bodies.ipynb](archive/repair_empty_bodies.ipynb) | Historical repair if a required empty body remains in Silver. Current ingestion rejects these rows, so this notebook normally has no work. | Updates only the matching body text and links. |
