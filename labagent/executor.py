"""D1: the lab's six behaviours; every other message, and every cancel, is the TCK executor's."""

import asyncio
from collections.abc import Callable, Iterable

from a2a.helpers.proto_helpers import new_task_from_user_message
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue import EventQueue
from a2a.server.tasks.task_updater import TaskUpdater
from a2a.types import Part, Task, TaskState

from labagent.store import LabStore

PREFIX = "lab-"
# `lab-stream`'s one artifact, which it sends piece by piece.
ARTIFACT = "answer"
PIECES = ("Paris ", "is the ", "capital.")


class LabExecutor(AgentExecutor):
    """D1: a `messageId` that starts with `lab-` picks a behaviour, message by message."""

    def __init__(self, tck: AgentExecutor, store: LabStore) -> None:
        self.tck = tck
        self.store = store
        # For each running `lab-stream` task, the `lab-next`s that wait for a step.
        self.waiting: dict[str, asyncio.Queue[asyncio.Future[bool]]] = {}

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        message = context.message
        task_id, context_id = context.task_id, context.context_id
        if (
            message is None
            or task_id is None
            or context_id is None
            or not message.message_id.startswith(PREFIX)
        ):
            await self.tck.execute(context, event_queue)
            return

        updater = TaskUpdater(event_queue, task_id, context_id)
        message_id = message.message_id

        if message_id.startswith("lab-message"):
            await self._reply(updater, event_queue, "A direct answer, with no task.")
            return

        if message_id.startswith("lab-next"):
            stepped = await self._next(message.reference_task_ids)
            text = "One step further." if stepped else "No task here waits for a step."
            await self._reply(updater, event_queue, text)
            return

        if message_id.startswith("lab-stream"):
            await self._stream(context, updater, event_queue, task_id)
            return

        if message_id.startswith("lab-work"):
            if context.current_task is None:
                # Born WORKING: after SUBMITTED, the next GetTask would race the agent.
                task = new_task_from_user_message(message)
                task.status.state = TaskState.TASK_STATE_WORKING
                task.status.timestamp.GetCurrentTime()
                await event_queue.enqueue_event(task)
            else:
                await updater.start_work()
            # Nothing sets the event: the SDK cancels the wait.
            await asyncio.Event().wait()
            return

        if context.current_task is None:
            await event_queue.enqueue_event(new_task_from_user_message(message))

        if message_id.startswith("lab-ask"):
            question = updater.new_agent_message([Part(text="Which city?")])
            await updater.requires_input(question)
        elif message_id.startswith("lab-reject"):
            reason = updater.new_agent_message([Part(text="I will not do this.")])
            await updater.reject(reason)
        else:
            names = "lab-message, lab-ask, lab-reject, lab-work, lab-stream or lab-next"
            why = updater.new_agent_message(
                [Part(text=f"Unknown lab prefix. Use {names}.")]
            )
            await updater.failed(why)

    async def _reply(
        self, updater: TaskUpdater, event_queue: EventQueue, text: str
    ) -> None:
        """Answers with a Message and no task."""
        answer = updater.new_agent_message([Part(text=text)])
        # The helper names a task that does not exist.
        answer.ClearField("task_id")
        await event_queue.enqueue_event(answer)

    async def _next(self, task_ids: Iterable[str]) -> bool:
        """Lets each named stream take one step; true once a step is saved."""
        loop = asyncio.get_running_loop()
        steps: list[asyncio.Future[bool]] = []
        for task_id in dict.fromkeys(task_ids):  # once, if named twice
            if (queue := self.waiting.get(task_id)) is not None:
                steps.append(loop.create_future())
                queue.put_nowait(steps[-1])
        return any(await asyncio.gather(*steps))

    async def _stream(
        self,
        context: RequestContext,
        updater: TaskUpdater,
        event_queue: EventQueue,
        task_id: str,
    ) -> None:
        """`lab-stream`: one artifact in three pieces, a `lab-next` for each of two."""
        queue: asyncio.Queue[asyncio.Future[bool]] = asyncio.Queue()
        self.waiting[task_id] = queue
        step: asyncio.Future[bool] | None = None

        async def send(piece: int) -> None:
            await updater.add_artifact(
                [Part(text=PIECES[piece])],
                artifact_id=ARTIFACT,
                append=piece > 0 or None,
                last_chunk=piece == len(PIECES) - 1 or None,
            )

        async def saved(seen: Callable[[Task], bool]) -> None:
            await self.store.until(task_id, context.call_context, seen)

        try:
            if context.current_task is None:
                assert context.message is not None
                await event_queue.enqueue_event(
                    new_task_from_user_message(context.message)
                )
            await updater.start_work()
            await send(0)

            step = await queue.get()
            await send(1)
            # The task's one artifact is the one that `send` makes.
            await saved(lambda task: _parts(task) >= 2)
            _finish(step, True)

            step = await queue.get()
            await send(2)
            await updater.complete()
            await saved(
                lambda task: task.status.state == TaskState.TASK_STATE_COMPLETED
            )
            _finish(step, True)
        finally:
            # A cancel ends here too: nobody who still waits gets a step. After a
            # cancel the answer does not tell whether the piece was saved (`GetTask`
            # does): it may be on its way to the store.
            del self.waiting[task_id]
            if step is not None:
                _finish(step, False)
            while not queue.empty():
                _finish(queue.get_nowait(), False)

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        await self.tck.cancel(context, event_queue)


def _parts(task: Task) -> int:
    """The number of parts of `lab-stream`'s artifact, as far as the task holds it."""
    return sum(len(a.parts) for a in task.artifacts if a.artifact_id == ARTIFACT)


def _finish(step: asyncio.Future[bool], stepped: bool) -> None:
    # Done already: answered, or its `lab-next` was given up.
    if not step.done():
        step.set_result(stepped)
