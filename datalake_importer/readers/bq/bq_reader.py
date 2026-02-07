import logging
import time

import polars as pl
from google.cloud import bigquery

from datalake_importer.utils.typesafe_config import AppConfig


class BQReader:
    """Handles low-level BigQuery data retrieval using Polars/Arrow."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)

    def _get_query(self) -> str:
        return f"""
            SELECT id, pubkey, created_at, kind,
                   TIMESTAMP_SECONDS(created_at) as human_created_at
            FROM `{self.config.select_bq_url}`
            ORDER BY created_at DESC
        """

    async def fetch_dataframe(self) -> pl.DataFrame:
        """Connects to BQ and returns a Polars DataFrame."""
        client = bigquery.Client()
        self.logger.info(f"Fetching data from {self.config.select_bq_url}...")

        start_time = time.time()
        try:
            query_job = client.query(self._get_query())
            df = pl.from_arrow(query_job.to_arrow())

            self.logger.info(f"✅ Data fetched: {df.height} rows in {time.time() - start_time:.2f}s")
            return df
        except Exception as e:
            self.logger.error(f"❌ BigQuery Fetch Error: {e}")
            raise
