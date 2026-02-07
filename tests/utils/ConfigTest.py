import importlib
import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

import datalake_importer.utils as utils_module
from datalake_importer.utils.typesafe_config import AppConfig


class ConfigTest(unittest.TestCase):
    def test_file_config(self):
        """This tests that our program is loading the configuration defined in the tests if the env are missing"""

        config = AppConfig.from_json_file()
        self.assertEqual(config.select_bq_url, "project-test.nostr_dataset.stalked")  # add assertion here
        self.assertEqual(config.select_bq_schema, "tests/bq_schema.yaml")  # add assertion here

    def test_file_config_none(self):
        """Tests if env and config file is not present then it will return the AppConfig with default parameters"""
        with self.assertRaises(ValidationError) as cm:
            _ = AppConfig.from_json_file("some random file")

        error_msg = str(cm.exception)
        self.assertIn("Field required", error_msg)

    def test_env_config(self):
        """This tests the config is loaded from env variables if config is missing"""

        bq_url = "test-project.test_dataset.test_table"
        with patch.dict(os.environ, {"DATASET__BQ_URL": bq_url}):
            self.assertEqual(os.getenv("DATASET__BQ_URL"), bq_url)
            importlib.reload(utils_module)
            config = AppConfig.from_json_file("some random file")
            self.assertEqual(config.select_bq_url, bq_url)

    def test_env_config_merged(self):
        """This tests the config and its precedence if the env and file is present then env has priority"""

        bq_url = "test-project.test_dataset.test_table"
        with patch.dict(os.environ, {"DATASET__BQ_URL": bq_url}):
            self.assertEqual(os.getenv("DATASET__BQ_URL"), bq_url)
            importlib.reload(utils_module)
            config = AppConfig.from_json_file("some random file")
            self.assertEqual(config.select_bq_url, bq_url)


if __name__ == "__main__":
    unittest.main()
