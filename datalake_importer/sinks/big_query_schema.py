from datetime import datetime
from typing import Any

import yaml
from google.cloud import bigquery

from datalake_importer.utils.logger_mixin import LoggerMixin
from datalake_importer.utils.typesafe_config import AppConfig


class BigQuerySchema(LoggerMixin):
    def __init__(self, config: AppConfig):
        self.config = config
        self._cached_schema: list[bigquery.SchemaField] | None = None

    def load_schema(self):
        """Loading the schema from the YAML file with caching."""

        if self._cached_schema is not None:
            return self._cached_schema
        try:
            with open(self.config.select_bq_schema) as f:
                schema_dict = yaml.safe_load(f)
            self._cached_schema = [bigquery.SchemaField(**field) for field in schema_dict]
            return self._cached_schema
        except Exception as e:
            self.logger.error(f"Failed to load schema from {self.config.select_bq_schema}: {e}")
            raise

    def verify_schema_match(
        self,
        actual_schema: list[bigquery.SchemaField],
        expected_schema: list[bigquery.SchemaField] = None,
    ) -> bool:
        """Compare actual table schema with expected schema, checking names, types, and modes."""

        if expected_schema is None:
            expected_schema = self.load_schema()

        actual_map = {f.name: f for f in actual_schema}
        expected_map = {f.name: f for f in expected_schema}

        is_valid = True

        # Check for missing fields
        missing = set(expected_map.keys()) - set(actual_map.keys())
        if missing:
            self.logger.error(f"Schema mismatch: Missing fields in BigQuery: {missing}")
            is_valid = False

        # Check for type/mode mismatches on common fields
        for name in set(expected_map.keys()) & set(actual_map.keys()):
            exp = expected_map[name]
            act = actual_map[name]
            # Logic: If one is TIMESTAMP and other is INTEGER, they are compatible for Unix timestamps
            is_timestamp_compat = exp.field_type in (
                "TIMESTAMP",
                "INTEGER",
            ) and act.field_type in ("TIMESTAMP", "INTEGER")

            if not is_timestamp_compat and exp.field_type != act.field_type or exp.mode != act.mode:
                self.logger.error(f"Field {name} mismatch: Expected {exp.field_type}/{exp.mode}, found {act.field_type}/{act.mode}")
                is_valid = False

            if exp.mode != act.mode:
                self.logger.error(f"Field {name} mode mismatch: Expected {exp.mode}, found {act.mode}")
                is_valid = False

        extra = set(actual_map.keys()) - set(expected_map.keys())
        if extra:
            self.logger.warning(f"BigQuery table has extra fields not in YAML: {extra}")

        return is_valid

    def validate_row(self, row: dict[str, Any], schema: list[bigquery.SchemaField] = None) -> bool:
        """Validate a single row against schema requirements and types."""
        if schema is None:
            schema = self.load_schema()

        for field in schema:
            val = row.get(field.name)

            if field.mode == "REQUIRED" and val is None:
                raise ValueError(f"Required field '{field.name}' is missing or null")

            if val is not None:
                if field.mode == "REPEATED" and not isinstance(val, list):
                    raise TypeError(f"Field '{field.name}' is REPEATED; expected list, got {type(val).__name__}")

                if field.field_type == "INTEGER" and not isinstance(val, int):
                    raise TypeError(f"Field '{field.name}' must be INTEGER, got {type(val).__name__}")

                # RELAXED TIMESTAMP CHECK: BigQuery's insert_rows_json accepts ISO strings OR Unix integers
                elif field.field_type == "TIMESTAMP":
                    if not isinstance(val, datetime | str | int | float):
                        raise TypeError(f"Field '{field.name}' must be a valid TIMESTAMP (datetime, ISO string, or numeric epoch)")

        return True
