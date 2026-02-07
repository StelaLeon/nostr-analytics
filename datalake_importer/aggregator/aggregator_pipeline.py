import logging

from datalake_importer.aggregator.stats_engine import StatsEngine
from datalake_importer.readers.bq.bq_reader import BQReader
from datalake_importer.utils import AppConfig


class AggregatorPipeline:
    """The main entry point for running the analysis pipeline."""

    def __init__(self, config_path: str = "config.json"):
        self.config = AppConfig.from_json_file(config_path)
        self.reader = BQReader(self.config)
        self.engine = StatsEngine()
        self.logger = logging.getLogger("AggregatorPipeline")

    async def run_analytics(self):
        raw_data = await self.reader.fetch_dataframe()

        if raw_data.is_empty():
            self.logger.warning("No data found to aggregate.")
            return None, None

        daily_stats = self.engine.calc_daily_stats(raw_data)
        user_features = self.engine.calc_user_features(raw_data)

        return daily_stats.to_pandas(), user_features.to_pandas()
