import unittest

import polars as pl
import pytest

from datalake_importer.aggregator.stats_engine import StatsEngine


@pytest.mark.unit
class OverallAggregatorTest(unittest.TestCase):
    def setUp(self):
        self.test_dataset = pl.read_csv("tests/my_results_top20_selcols.csv", try_parse_dates=True)
        self.engine = StatsEngine()

    @pytest.mark.unit
    def test_overall_aggregation(self):
        """Test that user-level features are calculated correctly"""

        expected_npub = "npub1pu3tuet8pgwkxxcktpcdkd54sp60au5j677xlu0nz7033d9scq7seehq0x"

        overall_pl = self.engine.calc_user_features(self.test_dataset)
        user_res = overall_pl.filter(pl.col("npub") == expected_npub)
        self.assertEqual(user_res.height, 1, "Should have exactly one row for this user")
        row = user_res.to_dicts()[0]

        self.assertEqual(row["total_messages"], 5)
        self.assertEqual(row["unique_kinds"], 1)
        self.assertEqual(row["frequency"], 1.25)

    @pytest.mark.unit
    def test_daily_aggregation(self):
        """Test that daily stats and top user extraction works"""

        df = self.test_dataset

        df_daily = self.engine.calc_daily_stats(df)

        # 2. Correct Polars syntax for top users: group_by -> agg -> sort -> head
        top_users_df = df_daily.group_by("npub").agg(pl.col("count").sum().alias("total")).sort("total", descending=True).head(500)

        top_npubs = top_users_df.get_column("npub").to_list()

        # Check our chatty user is in the list
        test_npub = "npub1pu3tuet8pgwkxxcktpcdkd54sp60au5j677xlu0nz7033d9scq7seehq0x"
        self.assertIn(test_npub, top_npubs)

        user_daily = df_daily.filter(pl.col("npub") == test_npub)
        self.assertEqual(user_daily.height, 2, "User should have activity on 2 distinct days")

    @pytest.mark.unit
    def test_visualization_format(self):
        df_pd = self.engine.calc_daily_stats(self.test_dataset).to_pandas()

        required = ["npub", "date", "kind", "count"]
        for col in required:
            self.assertIn(col, df_pd.columns, f"Column {col} missing from engine output")
