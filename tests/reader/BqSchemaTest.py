import pytest
from google.cloud import bigquery

from datalake_importer.readers.nostr.nostr_event import Message
from datalake_importer.sinks.big_query_schema import BigQuerySchema
from datalake_importer.utils import Config


@pytest.mark.unit
class TestBigQuerySchema:
    @pytest.fixture(autouse=True)
    def setup(self):
        """Initialize the schema client once per test."""
        try:
            config = Config("tests/config.json")
            self.bq_schema_client = BigQuerySchema(config)
            self.schema = self.bq_schema_client.load_schema()

        except FileNotFoundError:
            pytest.skip("Test configuration or schema file not found.")

    def test_message_validation_against_schema(self):
        """Test that a valid message passes validation"""

        event_id = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
        pub_key = "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        created_at = 1699564800
        kind = 1
        tags = [
            ["e", "referenced_event_id_here"],
            ["p", "referenced_pubkey_here"],
            ["t", "nostr"],
        ]
        content = "Hello Nostr! This is my first note."
        sig = "9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba"

        example_event = {
            "id": event_id,
            "pubkey": pub_key,
            "created_at": created_at,
            "kind": kind,
            "tags": tags,
            "content": content,
            "sig": sig,
        }
        event = Message(**example_event)
        event._relay_url = "relay_url"
        event._processed_at = 1223344554
        event._raw_event = "some raw event"

        assert self.bq_schema_client.validate_row(event.to_dict(), self.schema) is True
        # Changed from self.assertTrue to plain assert
        assert self.bq_schema_client.validate_row(event.to_dict(), self.schema) is True

    @pytest.mark.parametrize(
        "invalid_input, expected_error, error_match",
        [
            # Case 1: Wrong type for 'kind'
            (
                {
                    "kind": "1",
                    "id": "id",
                    "pubkey": "pk",
                    "created_at": 123,
                    "sig": "s",
                    "processed_at": 123,
                },
                TypeError,
                "must be INTEGER",
            ),
            # Case 2: Missing REQUIRED field 'id'
            (
                {
                    "pubkey": "pk",
                    "created_at": 123,
                    "kind": 1,
                    "sig": "s",
                    "processed_at": 123,
                },
                ValueError,
                "id' is missing",
            ),
            # Case 3: Tags is string instead of a list (REPEATED)
            (
                {
                    "id": "i",
                    "pubkey": "p",
                    "created_at": 1,
                    "kind": 1,
                    "sig": "s",
                    "processed_at": 1,
                    "tags": "not_list",
                },
                TypeError,
                "expected list",
            ),
            # Case 4: Invalid TIMESTAMP type
            (
                {
                    "id": "i",
                    "pubkey": "p",
                    "created_at": 1,
                    "kind": 1,
                    "sig": "s",
                    "processed_at": [2023],
                },
                TypeError,
                "must be a valid TIMESTAMP",
            ),
        ],
    )
    def test_validation_failures(self, invalid_input, expected_error, error_match):
        """Parameterized test to verify all validation failure modes"""
        with pytest.raises(expected_error, match=error_match):
            self.bq_schema_client.validate_row(invalid_input, self.schema)

    def test_schema_match_verification(self):
        """Test the verify_schema_match logic"""
        actual_bq_schema = self.bq_schema_client.load_schema()

        assert self.bq_schema_client.verify_schema_match(actual_bq_schema) is True

        mismatch_schema = []
        for field in actual_bq_schema:
            if field.name == "kind":
                mismatch_schema.append(bigquery.SchemaField("kind", "STRING", mode="REQUIRED"))
            else:
                mismatch_schema.append(field)

        assert self.bq_schema_client.verify_schema_match(mismatch_schema) is False
        assert self.bq_schema_client.verify_schema_match(actual_bq_schema[:-1]) is False
