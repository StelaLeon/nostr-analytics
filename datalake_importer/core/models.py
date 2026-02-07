from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Iterator
from typing import Any, TypeVar

RecordT = TypeVar("RecordT")  # dict[str, Any]


class DataSource[RecordT](ABC):
    """Abstract base class for data sources"""

    async def open(self) -> None:
        """Initialize resources"""
        pass

    @abstractmethod
    async def read(self) -> AsyncIterator[dict[str, Any]]:
        "Read data and yield records one by one"
        yield {}  # dummy yield to keep it an async generator

    @abstractmethod
    async def close(self) -> None:
        """Clean up the resources"""
        pass

    async def __aenter__(self) -> "DataSource[RecordT]":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool | None:
        await self.close()
        return None


class DataSink[RecordT](ABC):
    """Abstract base class for data sinks"""

    async def open(self) -> None:
        """Initialize the sink"""
        return None

    async def write(self, record: RecordT) -> None:
        """Write a single record"""
        raise NotImplementedError("write() must be implemented in a subclass")

    async def write_batch(self, records: Iterator[RecordT]) -> None:
        """Write a batch of records"""
        for record in records:
            await self.write(record)

    async def flush(self) -> None:
        """Flush the batch to the db"""
        return None

    async def close(self) -> None:
        """Flush and clean up resources"""
        return None

    @abstractmethod
    async def _initialize_db_storage(self, record: RecordT):
        """Write a single record"""
        pass

    @abstractmethod
    async def _flush_batch(self):
        """Flush the batch to the db"""
        pass

    async def __aenter__(self) -> "DataSink[RecordT]":
        await self.open()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool | None:
        await self.close()
        return None
