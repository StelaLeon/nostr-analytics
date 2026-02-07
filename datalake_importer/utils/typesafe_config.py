import json
import logging
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatasetConfig(BaseModel):
    """Configuration manager that loads from file first, then environment variables."""

    bq_url: str = Field(
        description="BigQuery table URL in format: project.dataset.table",
    )

    bq_schema: str = Field(
        default="bq_schema.yaml",
        description="Path to BigQuery schema file",
    )

    @field_validator("bq_url")
    @classmethod
    def validate_and_clean_bq_url(cls, v: str) -> str:
        """Validate BigQuery URL format and remove backticks."""

        v = v.strip("`").strip()
        # format: project.dataset.table
        parts = v.split(".")

        if len(parts) != 3:
            raise ValueError(f"BigQuery URL must be in format: 'project.dataset.table', got {v}")

        if any(not part.strip() for part in parts):
            raise ValueError("Big Query URL parts cannot be empty")

        return v


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level",
    )
    file: str = Field(
        default="app.log",
        description="Log file path",
    )

    @field_validator("file")
    @classmethod
    def create_log_directory(cls, v: str) -> str:
        """Ensure log directory exists."""
        log_path = Path(v)
        if log_path.parent != Path("."):
            log_path.parent.mkdir(parents=True, exist_ok=True)
        return v


class AppConfig(BaseSettings):
    """
    Main application configuration.

    Loads configuration from:
    1. JSON config file (if found)
    2. Environment variables (override file values)

    Environment variables use double underscore for nesting:
    - DATASET__BQ_URL="project.dataset.table"
    - LOGGING__LEVEL="DEBUG"
    """

    dataset: DatasetConfig = Field(default_factory=DatasetConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    model_config = SettingsConfigDict(
        env_nested_delimiter="__",  # Use DATASET__BQ_URL for nested values
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def from_json_file(cls, filepath: str | Path | None = None):
        """
        Load configuration from JSON file with automatic file discovery.

        Args:
            filepath: Path to config file. If None, searches standard locations:
                - ./tests/config.json
                - ./config/config.json
                - ~/.datalake/config.json
                - /etc/datalake/config.json

        Returns:
            AppConfig instance with values from file + environment variables


        Examples:
            >>> config = AppConfig.from_json_file()  #This actually auto-discovers the file
            >>> config = AppConfig.from_json_file("my_config.json")
        """
        if filepath is None:
            filepath = cls._find_config_file()

        if filepath and Path(filepath).exists():
            try:
                with open(filepath) as f:
                    data = json.load(f)
                logging.info(f"Configuration loaded from: {filepath}")

                return cls(**data)

            except json.JSONDecodeError as e:
                logging.error(f"Invalid JSON in config file {filepath}: {e}")
                logging.warning("Using defaults and environment variables only")

            except Exception as e:
                logging.error(f"Error reading config file {filepath}: {e}")
                logging.warning("Using defaults and environment variables only")

        if filepath is None:
            logging.info("No config file found. Using defaults and environment variables.")

        return cls()

    @staticmethod
    def _find_config_file() -> Path | None:
        possible_paths = [
            Path("config/config.json"),
            Path.home() / ".datalake" / "config.json",
            Path("/etc/datalake/config.json"),
            Path("tests/config.json"),
        ]
        for path in possible_paths:
            if path.exists() and path.is_file():
                logging.debug(f"Found config file: {path}")
                return path

        return None

    @property
    def select_bq_url(self) -> str:
        """Get BigQuery URL (backward compatibility)."""
        return self.dataset.bq_url

    @property
    def select_bq_schema(self) -> str:
        """Get BigQuery schema path (backward compatibility)."""
        return self.dataset.bq_schema
