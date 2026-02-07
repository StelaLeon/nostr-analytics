import time
from collections.abc import Iterator

from google.cloud import bigquery
from google.cloud.exceptions import NotFound

from datalake_importer.core.models import DataSink
from datalake_importer.readers.nostr.nostr_event import Message
from datalake_importer.utils.logger_mixin import LoggerMixin
from datalake_importer.utils.typesafe_config import AppConfig

from .big_query_schema import BigQuerySchema


class BigQuerySink(DataSink, BigQuerySchema, LoggerMixin):
    def __init__(self, project_id: str, dataset_id: str, table_id: str, config: AppConfig):
        """
        Initialize the Nostr to BigQuery pipeline

        Args:
            project_id: Google Cloud project ID
            dataset_id: BigQuery dataset ID
            table_id: BigQuery table ID
        """
        BigQuerySchema.__init__(self, config)
        LoggerMixin.__init__(self)

        self.project_id = project_id
        self.dataset_id = dataset_id
        self.table_id = table_id
        self.config = config

        self.bq_client = bigquery.Client(project=project_id)
        self.table_ref = self.bq_client.dataset(dataset_id).table(table_id)

        # Buffer for batch inserts
        self.batch_buffer = []
        self.batch_size = 100
        self.last_flush = time.time()
        self.flush_interval = 30  # seconds

    async def open(self) -> None:
        """Initialize the sink and BigQuery storage"""
        await self._initialize_db_storage()

    async def _initialize_db_storage(self):
        """Create a BigQuery table with the appropriate schema if it doesn't exist"""

        schema = self.load_schema()

        try:
            self.bq_client.get_table(self.table_ref)
            self.verify_schema(self.bq_client, self.config.select_bq_url)
            self.logger.info(f"Table {self.table_id} already exists")

        except NotFound:
            table = bigquery.Table(self.table_ref, schema=schema)
            table.time_partitioning = bigquery.TimePartitioning(type_=bigquery.TimePartitioningType.DAY, field="created_at")
            self.bq_client.create_table(table)
            self.logger.info(f"Created table {self.table_id}")

    def verify_schema(self, client, bq_table_url):
        """This is verifying the schema defined here against the bq table schema."""
        table = client.get_table(bq_table_url)
        actual_schema = table.schema
        self.verify_schema_match(actual_schema)

    async def write(self, record: Message) -> None:
        """Write a record to the buffer and flush if necessary"""
        self.batch_buffer.append(record)

        if (len(self.batch_buffer) >= self.batch_size) or (time.time() - self.last_flush >= self.flush_interval):
            await self.flush()

    async def flush(self) -> None:
        """Flush the current buffer to BigQuery"""

        if not self.batch_buffer:
            return
        await self._flush_batch(self.batch_buffer)

    async def _flush_batch(self, batch_messages: Iterator[Message]):
        """Flush the current batch to BigQuery"""

        batch_list = list(batch_messages)
        if not batch_list:
            return

        self.logger.info("Flushing batch messages")

        try:
            table = self.bq_client.get_table(self.table_ref)
            rows = [msg.to_dict() for msg in batch_list]

            errors = self.bq_client.insert_rows_json(table, rows)
            self.logger.info(f"batch messages {len(batch_messages)}")
            if errors:
                self.logger.error(f"BigQuery insert errors: {errors}")
            else:
                self.logger.info(f"Successfully inserted {len(batch_messages)} events")

            self.batch_buffer.clear()
            self.last_flush = time.time()

        except Exception as e:
            self.logger.error(f"Error flushing to BigQuery: {e}")

    async def close(self):
        """Close the sink and flush any remaining records"""

        self.logger.info("Closing the BigQuery sink")
        await self.flush()
        self.batch_buffer.clear()
