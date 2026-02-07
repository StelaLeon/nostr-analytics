import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import websockets

from datalake_importer.core.models import DataSource
from datalake_importer.readers.nostr.nostr_event import Message

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NostrQuery:
    authors: list[str]
    kinds: list[int]
    since: int
    limit: int = 100


class NostrSource(DataSource[Message]):
    def __init__(self, relays: list[str] | None = None, batch_size: int = 100):
        self.relays = relays or ["wss://relay.damus.io"]
        self.batch_buffer = []
        self.batch_size = batch_size
        self._stop = asyncio.Event()
        self.running = True
        self.call_count = 0
        logger.info(f"🔧 NostrSource initialized with batch_size={batch_size}")

    def configure(self, *, authors: list[str], kinds: list[int], since: int, limit: int = 100) -> None:
        self.query = NostrQuery(authors=authors, kinds=kinds, since=since, limit=limit)

    async def read(self, authors, kinds, since) -> AsyncIterator[dict[str, Any]]:
        """
        This should be an async generator that yields events one by one,
        not a function that returns a list and gets called repeatedly.
        """
        self.call_count += 1
        logger.info(f"🚀 NostrSource.read() called - CALL #{self.call_count}")

        # If this is being called too many times, something is wrong with the caller
        if self.call_count > 1:
            logger.warning(f"⚠️ read() called {self.call_count} times! This suggests an infinite loop in calling code.")
            # Add a small delay to prevent runaway CPU usage
            await asyncio.sleep(1)

        events_yielded = 0

        try:
            logger.warning(f"📡 Connecting to relay for author {authors[0][:8]}...")

            async with websockets.connect("wss://relay.damus.io") as websocket:
                subscription_id = f"main_{int(time.time())}"
                subscription_msg = [
                    "REQ",
                    subscription_id,
                    {
                        "authors": authors,
                        "kinds": kinds,
                        "since": since,
                        "limit": 100,
                    },
                ]

                logger.warning(f"📤 Sending subscription for {len(authors)} authors since {datetime.fromtimestamp(since)} aka {since}")
                await websocket.send(json.dumps(subscription_msg))

                async for message in websocket:
                    try:
                        data = json.loads(message)

                        if data[0] == "EVENT" and data[1] == subscription_id:
                            event = data[2]
                            events_yielded += 1

                            transformed_event = self._transform_nostr_event(event, "wss://relay.damus.io")

                            if transformed_event:
                                yield transformed_event

                        elif data[0] == "EOSE" and data[1] == subscription_id:
                            logger.warning(f"🏁 EOSE received. Yielded {events_yielded} events total.")
                            await websocket.send(json.dumps(["CLOSE", subscription_id]))
                            break

                        elif data[0] == "NOTICE":
                            logger.warning(f"⚠️  Relay notice: {data[1]}")

                    except json.JSONDecodeError as e:
                        logger.error(f"❌ JSON decode error: {e}")
                    except Exception as e:
                        logger.error(f"❌ Error processing message: {e}")

        except Exception as e:
            logger.error(f"❌ Error in read(): {e}")
            import traceback

            traceback.print_exc()

        logger.info(f"🔚 read() finished. Total events yielded: {events_yielded}")

    def _transform_nostr_event(self, event: dict[str, Any], relay_url: str) -> Message:
        """Transform Nostr event to your desired format"""
        try:
            processed_at = datetime.utcnow().isoformat()

            message_nostr = Message(**event)
            message_nostr._raw_event = json.dumps(event)
            message_nostr._relay_url = relay_url
            message_nostr._processed_at = processed_at

            return message_nostr

        except Exception as e:
            logger.error(f"❌ Error transforming event: {e}")
            return None

    async def close(self):
        """Clean up websocket or other resources"""
        logger.info("🔚 NostrSource.close() called")
        self.running = False
