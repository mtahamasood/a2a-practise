"""D1: the in-memory task store, which also says when a task was saved."""

import asyncio
from collections.abc import Callable

from a2a.server.context import ServerCallContext
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.types import Task


class LabStore(InMemoryTaskStore):
    """The SDK's store, with a way to wait for a saved task."""

    def __init__(self) -> None:
        super().__init__()
        self.changed = asyncio.Condition()

    async def save(self, task: Task, context: ServerCallContext) -> None:
        await super().save(task, context)
        async with self.changed:
            self.changed.notify_all()

    async def until(
        self,
        task_id: str,
        context: ServerCallContext,
        seen: Callable[[Task], bool],
    ) -> None:
        """Returns once the saved task is one that `seen` accepts."""
        async with self.changed:
            # Read under the condition, so no save falls between the look and the wait.
            while (task := await self.get(task_id, context)) is None or not seen(task):
                await self.changed.wait()
