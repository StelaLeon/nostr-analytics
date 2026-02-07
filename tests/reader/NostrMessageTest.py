import unittest

import pytest
from pydantic import ValidationError

from datalake_importer.readers.nostr.nostr_event import Message


@pytest.mark.unit
class NostrMessageTest(unittest.TestCase):
    @pytest.mark.unit
    def test_message_parsing(self):
        """This is testing a message is deserialized just fine, while producing the same serialized string back"""
        import json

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

        self.assertEqual(event.id, event_id)
        self.assertEqual(event.pubkey, pub_key)
        self.assertEqual(event.created_at, created_at)
        self.assertEqual(event.kind, kind)
        # the json does not know what a tuple is, therefore it will deser/ser and fail on differences [ vs (
        # adding more logic to replace or verify the tags is overkill, so i check the tags as part of full json str
        # self.assertEqual(event.tags, tags)
        self.assertEqual(event.content, content)
        self.assertEqual(event.sig, sig)

        ev_str = json.dumps(event.model_dump(), sort_keys=True, separators=(",", ":"))
        self.assertEqual(json.loads(ev_str), example_event)

    @pytest.mark.unit
    def test_message_parsing_hex_error_id(self):
        """This is testing a message is failing with hex validation error on id"""
        event_id = "a1b2c3d4e5f607f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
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
        with self.assertRaises(ValidationError) as cm:
            Message(**example_event)
        self.assertIn(
            "1 validation error for Message\nid\n  Value error, id must be 64 characters",
            str(cm.exception),
        )

    @pytest.mark.unit
    def test_message_parsing_hex_error_sig(self):
        """This is testing a message is failing with hex validation error on sig"""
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
        sig = "9876543210fedcba98766543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba"

        example_event = {
            "id": event_id,
            "pubkey": pub_key,
            "created_at": created_at,
            "kind": kind,
            "tags": tags,
            "content": content,
            "sig": sig,
        }
        with self.assertRaises(ValidationError) as cm:
            Message(**example_event)
        self.assertIn(
            "1 validation error for Message\nsig\n  Value error, sig must be 128 characters ",
            str(cm.exception),
        )

    @pytest.mark.unit
    def test_message_parsing_hex_error_id_sig(self):
        """This is testing a message is failing with hex validation error on id and sig while cumulating both errors"""
        event_id = "a1b2c3d4e5f60718293a4a1b2c3d4e5f60718293a4b5c6d7e8f90"
        pub_key = "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        created_at = 1699564800
        kind = 1
        tags = [
            ["e", "referenced_event_id_here"],
            ["p", "referenced_pubkey_here"],
            ["t", "nostr"],
        ]
        content = "Hello Nostr! This is my first note."
        sig = "9876543210fedcba98766543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba"

        example_event = {
            "id": event_id,
            "pubkey": pub_key,
            "created_at": created_at,
            "kind": kind,
            "tags": tags,
            "content": content,
            "sig": sig,
        }
        with self.assertRaises(ValidationError) as cm:
            Message(**example_event)
        errors = cm.exception.errors()
        assert any(error["loc"] == ("id",) and "id must be 64 characters" in error["msg"] for error in errors)
        assert any(error["loc"] == ("sig",) and "sig must be 128 characters" in error["msg"] for error in errors)

    @pytest.mark.unit
    def test_message_parsing_pubkey_error(self):
        """This is testing a message is failing the deserialization if pubkey is not valid"""
        event_id = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
        pub_key = "1234567890ab234567890abcdef"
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

        with self.assertRaises(ValidationError) as cm:
            Message(**example_event)
        errors = cm.exception.errors()
        assert any(error["loc"] == ("pubkey",) and "pubkey must be 64 characters" in error["msg"] for error in errors)
