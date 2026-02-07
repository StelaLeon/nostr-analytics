import csv
import logging
import time
from collections.abc import Iterable
from pathlib import Path

from datalake_importer.core.models import DataSink
from datalake_importer.readers.nostr.nostr_event import Message
from datalake_importer.utils.logger_mixin import LoggerMixin
from datalake_importer.utils.typesafe_config import AppConfig

from .big_query_schema import BigQuerySchema

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CsvSink(DataSink, BigQuerySchema, LoggerMixin):
    def __init__(self, file_path: str, config: AppConfig):
        """
        Initialize the CSV sink
        """
        self.file_path = Path(file_path)
        self.config = config

        # Load schema once (no per-record regeneration)
        self.schema = self.load_schema()
        logger.info(f"Schema {self.schema} generated")

        # Buffer for batch inserts
        self.batch_buffer: list[Message] = []
        self.batch_size = 10
        self.last_flush = time.time()
        self.flush_interval = 30  # seconds

        # File handle for appending
        self.csv_file: object | None = None
        self.csv_writer: csv.DictWriter | None = None

    async def open(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_db_storage()
        self._open_csv_writer()

    def _initialize_db_storage(self) -> None:
        """Create CSV file with headers if it doesn't exist"""
        if not self.file_path.exists():
            try:
                with open(self.file_path, "w", newline="", encoding="utf-8") as csvfile:
                    field_names = [field.name for field in self.schema]
                    writer = csv.DictWriter(csvfile, fieldnames=field_names)
                    writer.writeheader()
                    logger.info(f"Created CSV file with headers at {self.file_path}")
            except Exception as e:
                logger.error(f"Error creating CSV file: {e}")
                raise

    def _open_csv_writer(self) -> None:
        """Open CSV file in append mode and create writer (do NOT rewrite header)."""
        if self.csv_file is None:
            self.csv_file = open(self.file_path, "a", newline="", encoding="utf-8")
            field_names = [field.name for field in self.schema]
            self.csv_writer = csv.DictWriter(self.csv_file, fieldnames=field_names)

    async def write(self, record: Message):
        if self.csv_writer is None or self.csv_file is None:
            await self.open()

        self.batch_buffer.append(record)

        if (len(self.batch_buffer) >= self.batch_size) or (time.time() - self.last_flush >= self.flush_interval):
            await self.flush()

    async def flush(self) -> None:
        """Flush buffered records to disk."""
        await self._flush_batch(self.batch_buffer)

    async def _flush_batch(self, batch_messages: Iterable[Message]) -> None:
        batch_list = list(batch_messages)
        if not batch_list:
            return

        try:
            self._open_csv_writer()
            if self.csv_writer is None or self.csv_file is None:
                raise RuntimeError("CSV writer not initialized")

            for msg in batch_list:
                filtered_row = {col.name: msg.to_dict().get(col.name, "") for col in self.schema}
                self.csv_writer.writerow(filtered_row)

            self.csv_file.flush()
            logger.info(f"Successfully inserted {len(batch_list)} events")

            self.batch_buffer.clear()
            self.last_flush = time.time()
        except Exception as e:
            logger.error(f"Error flushing to CSV file: {e}")
            raise

    async def close(self):
        logger.info("Closing the CsvSink")
        try:
            await self.flush()
        finally:
            self.batch_buffer.clear()
            if self.csv_file is not None:
                self.csv_file.close()
            self.csv_file = None
            self.csv_writer = None
            logger.info("Closed CsvSink")
