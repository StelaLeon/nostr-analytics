import asyncio
import logging
import time

from .models import DataSink, DataSource

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NostrPipeline:
    """Pipeline that connects to nostr and read the data in batches and writes them to BigQuery"""

    def __init__(self, source: DataSource, sink: DataSink):
        """
        Initialize the Nostr to BigQuery pipeline

        Args:
            project_id: Google Cloud project ID
            dataset_id: BigQuery dataset ID
            table_id: BigQuery table ID
        """
        self.source = source
        self.sink = sink

    async def run(self, authors, kinds):
        """Execute the pipeline: source.read() --> sink.flush_to_db()"""

        logger.info("Starting the NostrBigQueryPipeline")
        since = int(time.time()) - 3600  # 1 hour ago
        try:
            async with self.source, self.sink:
                while True:
                    async_gen = self.source.read(authors, kinds, since)
                    read_results = [item async for item in async_gen]
                    if read_results:
                        latest_created_at = max(event.created_at for event in read_results)
                        since = max(since, latest_created_at) + 1
                    logger.info(f"Results read from nostr: {len(read_results)}")
                    await self.sink.write_batch(read_results)

        except asyncio.CancelledError:
            logger.info("Pipeline task was cancelled; shutting down cleanly.")
            raise
        except KeyboardInterrupt:
            logger.info("Done reading, stopping at the user input.")
        except Exception as e:
            logger.error(f"Error connecting to nostr from the data pipeline service: {e}")
        finally:
            try:
                await self.source.close()
            except Exception:
                logger.exception("Error while closing source")
            try:
                await self.sink.close()
            except Exception:
                logger.exception("Error while closing sink")
