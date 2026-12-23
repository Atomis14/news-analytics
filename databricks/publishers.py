# Publisher-specific S3 inputs and persistent Auto Loader checkpoints.
from pyspark.sql import functions as F

PUBLISHERS = {
    "kontrast": {
        "archive_path": "s3://databricks-news-articles/kontrast.at/",
        "checkpoint_path": "/Volumes/news-analytics/silver/article_ingestion_state/kontrast_articles",
    },
}


# Use the same identity for historical rows, new files and manual retries.
def article_id():
    return F.sha2(F.concat("publisher_id", F.lit("|"), "canonical_url"), 256)


# Add pipeline metadata after parsing and preserve first ingestion on updates.
def prepare_merge(articles, publisher_id):
    incoming = (articles
        .withColumn("publisher_id", F.lit(publisher_id))
        .withColumn("article_id", article_id())
        .withColumn("ingested_at", F.current_timestamp()))
    updates = ", ".join(
        f"target.`{name}` = source.`{name}`"
        for name in incoming.columns if name != "ingested_at"
    )
    return incoming, updates
