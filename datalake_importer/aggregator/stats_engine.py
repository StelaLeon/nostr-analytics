import polars as pl

from datalake_importer.utils import nostr_ser_des


class StatsEngine:
    """Stateless logic for calculating Nostr metrics."""

    @staticmethod
    def calc_daily_stats(df: pl.DataFrame) -> pl.DataFrame:
        """Aggregates message counts per user/day/kind."""

        return (
            df.with_columns(
                [
                    pl.col("human_created_at").dt.date().alias("date"),
                    pl.col("pubkey").map_elements(nostr_ser_des.hex_to_npub, return_dtype=pl.String).alias("npub"),
                ]
            )
            .group_by(["npub", "date", "kind"])
            .agg([pl.len().alias("count"), pl.col("id").first().alias("sample_id")])
        )

    @staticmethod
    def calc_user_features(df: pl.DataFrame) -> pl.DataFrame:
        """Extracts high-level features (First seen, frequency, activity span)."""

        return (
            df.with_columns(
                [
                    pl.col("human_created_at").dt.date().alias("date"),
                    pl.col("pubkey").map_elements(nostr_ser_des.hex_to_npub, return_dtype=pl.String).alias("npub"),
                ]
            )
            .group_by("npub")
            .agg(
                [
                    pl.col("date").min().alias("first_seen"),
                    pl.col("date").max().alias("last_seen"),
                    pl.len().alias("total_messages"),
                    pl.col("kind").n_unique().alias("unique_kinds"),
                ]
            )
            .with_columns(((pl.col("last_seen") - pl.col("first_seen")).dt.total_days() + 1).alias("days_active"))
            .with_columns((pl.col("total_messages") / pl.col("days_active")).alias("frequency"))
        )
