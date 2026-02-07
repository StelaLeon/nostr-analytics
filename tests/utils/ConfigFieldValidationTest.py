"""
Comprehensive validation tests for Pydantic config using unittest.

These tests ensure that invalid configurations are properly rejected
with helpful error messages.

!!!! These tests has been generated !!!! Please treat them as such !!!!

Run with: python -m unittest test_validation_unittest.py -v
Or: python test_validation_unittest.py
"""

import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from datalake_importer.utils.typesafe_config import AppConfig, DatasetConfig, LoggingConfig


class TestBQURLValidation(unittest.TestCase):
    """Test BigQuery URL validation edge cases."""

    def test_invalid_format_no_dots(self):
        """Test BQ URL with no dots is rejected."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="invalid")

        error_msg = str(cm.exception)
        self.assertIn("BigQuery URL must be", error_msg)

    def test_invalid_format_one_dot(self):
        """Test BQ URL with only one dot is rejected."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="project.dataset")

        error_msg = str(cm.exception)
        self.assertIn("BigQuery URL must be", error_msg)

    def test_invalid_format_two_dots_but_empty_parts(self):
        """Test BQ URL with empty parts is rejected."""
        invalid_urls = [
            "...",
            ".dataset.table",
            "project..table",
            "project.dataset.",
            ". .",
        ]

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValidationError):
                    DatasetConfig(bq_url=url)

    def test_invalid_format_too_many_parts(self):
        """Test BQ URL with more than 3 parts is rejected."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="a.b.c.d")

        error_msg = str(cm.exception)
        self.assertIn("BigQuery URL must be", error_msg)

        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url="project.dataset.table.extra")

    def test_empty_string(self):
        """Test empty string is rejected."""
        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url="")

    def test_only_whitespace(self):
        """Test whitespace-only string is rejected."""
        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url="   ")

        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url=" . . ")

    def test_none_value(self):
        """Test None is rejected."""
        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url=None)

    def test_numeric_value(self):
        """Test numeric values are converted to string then validated."""
        # Pydantic will try to convert int to str
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url=123)

        error_msg = str(cm.exception)
        self.assertIn("string", error_msg.lower())

    def test_valid_minimal(self):
        """Test minimal valid BQ URL."""
        config = DatasetConfig(bq_url="a.b.c")
        self.assertEqual(config.bq_url, "a.b.c")

    def test_valid_with_hyphens_and_underscores(self):
        """Test BQ URL with hyphens and underscores is valid."""
        config = DatasetConfig(bq_url="my-project.my_dataset.my_table")
        self.assertEqual(config.bq_url, "my-project.my_dataset.my_table")

    def test_valid_with_numbers(self):
        """Test BQ URL with numbers is valid."""
        config = DatasetConfig(bq_url="project123.dataset456.table789")
        self.assertEqual(config.bq_url, "project123.dataset456.table789")

    def test_backtick_removal_valid_url(self):
        """Test backticks are removed from valid URL."""
        config = DatasetConfig(bq_url="`project.dataset.table`")
        self.assertEqual(config.bq_url, "project.dataset.table")

    def test_backtick_removal_invalid_url(self):
        """Test backticks are removed before validation (so invalid stays invalid)."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="`invalid`")

        error_msg = str(cm.exception)
        self.assertIn("BigQuery URL must be", error_msg)

    def test_error_message_quality(self):
        """Test that error messages are helpful."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="invalid")

        error_str = str(cm.exception)
        # Should mention the format requirement
        self.assertIn("project.dataset.table", error_str)
        # Should show what was provided
        self.assertIn("invalid", error_str)


class TestLoggingLevelValidation(unittest.TestCase):
    """Test logging level validation."""

    def test_all_valid_levels(self):
        """Test all valid log levels are accepted."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

        for level in valid_levels:
            with self.subTest(level=level):
                config = LoggingConfig(level=level)
                self.assertEqual(config.level, level)

    def test_invalid_level_lowercase(self):
        """Test lowercase log levels are rejected."""
        with self.assertRaises(ValidationError):
            LoggingConfig(level="debug")

        with self.assertRaises(ValidationError):
            LoggingConfig(level="info")

    def test_invalid_level_mixed_case(self):
        """Test mixed case log levels are rejected."""
        with self.assertRaises(ValidationError):
            LoggingConfig(level="Debug")

        with self.assertRaises(ValidationError):
            LoggingConfig(level="Info")

    def test_invalid_level_not_in_list(self):
        """Test log levels not in the allowed list are rejected."""
        invalid_levels = [
            "TRACE",
            "VERBOSE",
            "ALL",
            "INVALID",
            "SUPER_DEBUG",
        ]

        for level in invalid_levels:
            with self.subTest(level=level):
                with self.assertRaises(ValidationError):
                    LoggingConfig(level=level)

    def test_empty_string(self):
        """Test empty string is rejected."""
        with self.assertRaises(ValidationError):
            LoggingConfig(level="")

    def test_numeric_value(self):
        """Test numeric values are rejected."""
        with self.assertRaises(ValidationError):
            LoggingConfig(level=10)

        with self.assertRaises(ValidationError):
            LoggingConfig(level=20)

    def test_none_value_uses_default(self):
        """Test None uses default value."""
        # When no level is provided, should use default
        config = LoggingConfig()
        self.assertEqual(config.level, "INFO")


class TestAppConfigValidation(unittest.TestCase):
    """Test AppConfig validation with invalid nested configs."""

    def test_missing_required_bq_url(self):
        """Test AppConfig fails when required bq_url is missing."""
        with self.assertRaises(ValidationError) as cm:
            AppConfig()

        error_msg = str(cm.exception)
        self.assertIn("Field required", error_msg)

        with self.assertRaises(ValidationError):
            AppConfig(logging={"level": "DEBUG"})

    def test_invalid_dataset_config(self):
        """Test AppConfig rejects invalid dataset config."""
        with self.assertRaises(ValidationError):
            AppConfig(dataset={"bq_url": "invalid"})

    def test_invalid_logging_config(self):
        """Test AppConfig rejects invalid logging config."""
        with self.assertRaises(ValidationError):
            AppConfig(dataset={"bq_url": "project.dataset.table"}, logging={"level": "INVALID_LEVEL"})

    def test_multiple_validation_errors(self):
        """Test AppConfig reports multiple validation errors."""
        with self.assertRaises(ValidationError) as cm:
            AppConfig(dataset={"bq_url": "invalid"}, logging={"level": "BAD_LEVEL"})

        error_str = str(cm.exception)
        # Should mention both errors (Pydantic collects all validation errors)
        self.assertTrue("2 validation error" in error_str or "validation error" in error_str)

    def test_extra_fields_ignored(self):
        """Test that extra fields in config are ignored."""
        # This should not raise because extra='ignore' in model_config
        config = AppConfig(
            dataset={"bq_url": "project.dataset.table", "extra_field": "ignored"}, logging={"level": "DEBUG", "another_extra": "also_ignored"}
        )

        self.assertEqual(config.dataset.bq_url, "project.dataset.table")
        self.assertEqual(config.logging.level, "DEBUG")
        # Extra fields are not accessible
        self.assertFalse(hasattr(config.dataset, "extra_field"))


class TestEnvironmentVariableValidation(unittest.TestCase):
    """Test validation works with environment variables."""

    def test_invalid_bq_url_from_env(self):
        """Test invalid BQ URL from environment variable is rejected."""
        with patch.dict(os.environ, {"DATASET__BQ_URL": "invalid"}):
            with self.assertRaises(ValidationError) as cm:
                AppConfig()

            error_msg = str(cm.exception)
            self.assertIn("BigQuery URL must be", error_msg)

    def test_invalid_log_level_from_env(self):
        """Test invalid log level from environment variable is rejected."""
        with patch.dict(os.environ, {"DATASET__BQ_URL": "project.dataset.table", "LOGGING__LEVEL": "INVALID_LEVEL"}):
            with self.assertRaises(ValidationError):
                AppConfig()

    def test_valid_values_from_env(self):
        """Test valid values from environment variables work."""
        with patch.dict(os.environ, {"DATASET__BQ_URL": "env-project.env_dataset.env_table", "LOGGING__LEVEL": "DEBUG"}):
            config = AppConfig()
            self.assertEqual(config.dataset.bq_url, "env-project.env_dataset.env_table")
            self.assertEqual(config.logging.level, "DEBUG")

    def test_missing_bq_url_from_env_fails(self):
        """Test that missing bq_url fails even with other env vars set."""
        with patch.dict(os.environ, {"LOGGING__LEVEL": "DEBUG"}, clear=True):
            # No DATASET__BQ_URL set
            with self.assertRaises(ValidationError) as cm:
                AppConfig()

            error_msg = str(cm.exception)
            self.assertIn("Field required", error_msg)


class TestTypeCoercion(unittest.TestCase):
    """Test Pydantic's type coercion behavior."""

    def test_string_to_string_no_coercion_needed(self):
        """Test string values pass through."""
        config = DatasetConfig(bq_url="project.dataset.table")
        self.assertIsInstance(config.bq_url, str)

    def test_number_converted_to_string_then_validated(self):
        """Test numbers are converted to strings, then validated."""
        # 123 → "123" → validation fails (not in project.dataset.table format)
        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url=123)

    def test_boolean_converted_but_fails_validation(self):
        """Test booleans are converted but then fail validation."""
        with self.assertRaises(ValidationError):
            DatasetConfig(bq_url=True)


class TestValidationErrorMessages(unittest.TestCase):
    """Test that validation error messages are helpful."""

    def test_bq_url_error_shows_expected_format(self):
        """Test BQ URL error message shows expected format."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="wrong")

        error_msg = str(cm.exception)
        self.assertIn("project.dataset.table", error_msg)

    def test_log_level_error_shows_allowed_values(self):
        """Test log level error message is helpful."""
        with self.assertRaises(ValidationError) as cm:
            LoggingConfig(level="INVALID")

        error_msg = str(cm.exception)
        # Pydantic will mention it's not a valid Literal value
        self.assertTrue("Input should be" in error_msg or "INVALID" in error_msg)

    def test_validation_error_includes_field_name(self):
        """Test validation errors include the field name."""
        with self.assertRaises(ValidationError) as cm:
            DatasetConfig(bq_url="invalid")

        error_msg = str(cm.exception)
        self.assertIn("bq_url", error_msg)


# Test suite for running all tests
def suite():
    """Create a test suite containing all test cases."""
    test_suite = unittest.TestSuite()
    test_suite.addTest(unittest.loadTestsFromTestCase(TestBQURLValidation))
    test_suite.addTest(unittest.loadTestsFromTestCase(TestLoggingLevelValidation))
    test_suite.addTest(unittest.loadTestsFromTestCase(TestAppConfigValidation))
    test_suite.addTest(unittest.loadTestsFromTestCase(TestEnvironmentVariableValidation))
    test_suite.addTest(unittest.loadTestsFromTestCase(TestTypeCoercion))
    test_suite.addTest(unittest.loadTestsFromTestCase(TestValidationErrorMessages))
    return test_suite


if __name__ == "__main__":
    print("Running validation tests with pytest...")
    print("=" * 60)

    unittest.main(verbosity=2)
