"""C1, C2: the lab executor's six behaviours, and what it leaves to the TCK's, on the real agent."""

import asyncio
import contextlib
import unittest
from collections.abc import AsyncGenerator, Callable
from types import SimpleNamespace
from typing import Any
from unittest import mock

from a2a.server.context import ServerCallContext
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.types import (
    CancelTaskRequest,
    GetTaskRequest,
    Message,
    Part,
    Role,
    SendMessageRequest,
    Task,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatusUpdateEvent,
)
from a2a.utils.errors import A2AError

from labagent.__main__ import build_card, load_executor
from labagent.executor import LabExecutor
from labagent.store import LabStore
from tests.launcher import LIMIT_S, Launcher, call, send_message, stream

STEP = "One step further."
NOTHING = "No task here waits for a step."
PIECES = ["Paris ", "is the ", "capital."]
# Far more turns of the event loop than a reply needs to reach the test.
TURNS = 1000


class LabExecutorTest(unittest.TestCase):
    agent: Launcher

    @classmethod
    def setUpClass(cls) -> None:
        cls.agent = Launcher()
        cls.addClassCleanup(cls.agent.stop)

    def send(self, message_id: str, **fields: Any) -> Any:
        """The `result` of one blocking `SendMessage`."""
        reply = send_message(self.agent.url, message_id, **fields)
        self.assertIn("result", reply)
        return reply["result"]

    def send_and_return(self, message_id: str, **fields: Any) -> Any:
        """The task of a `SendMessage` that does not wait for the task to end."""
        message = {
            "messageId": message_id,
            "role": "ROLE_USER",
            "parts": [{"text": "hello"}],
            **fields,
        }
        params = {"message": message, "configuration": {"returnImmediately": True}}
        reply = call(self.agent.url, "SendMessage", params)
        self.assertIn("result", reply)
        return reply["result"]["task"]

    def get(self, task_id: str) -> Any:
        return call(self.agent.url, "GetTask", {"id": task_id})["result"]

    def cancel(self, task_id: str) -> Any:
        return call(self.agent.url, "CancelTask", {"id": task_id})["result"]

    def history(self, task_id: str) -> list[str]:
        """The `messageId`s of the client's messages that the task holds."""
        return [
            message["messageId"]
            for message in self.get(task_id)["history"]
            if message["role"] == "ROLE_USER"
        ]

    def state(self, task: Any) -> str:
        state: str = task["status"]["state"]
        return state

    def said(self, task: Any) -> str:
        text: str = task["status"]["message"]["parts"][0]["text"]
        return text

    def test_message_has_a_context_and_no_task(self) -> None:
        result = self.send("lab-message-1")
        self.assertEqual(list(result), ["message"])
        message = result["message"]
        self.assertNotIn("taskId", message)
        self.assertTrue(message["contextId"])
        listed = call(self.agent.url, "ListTasks", {"contextId": message["contextId"]})[
            "result"
        ]
        self.assertEqual(listed["tasks"], [])

    def test_ask_waits_with_a_question(self) -> None:
        task = self.send("lab-ask-1")["task"]
        self.assertEqual(self.state(task), "TASK_STATE_INPUT_REQUIRED")
        self.assertTrue(self.said(task).endswith("?"), self.said(task))
        self.assertEqual(self.state(self.get(task["id"])), "TASK_STATE_INPUT_REQUIRED")
        again = self.send("lab-ask-7", taskId=task["id"])["task"]
        self.assertEqual(again["id"], task["id"])
        self.assertEqual(self.history(task["id"]), ["lab-ask-1", "lab-ask-7"])

    def test_reject_ends_a_new_and_a_waiting_task(self) -> None:
        new = self.send("lab-reject-1")["task"]
        waiting = self.send("lab-ask-2")["task"]
        rejected = self.send("lab-reject-2", taskId=waiting["id"])["task"]
        self.assertEqual(rejected["id"], waiting["id"])
        self.assertEqual(self.history(waiting["id"]), ["lab-ask-2", "lab-reject-2"])
        for task in (new, rejected):
            self.assertEqual(self.state(task), "TASK_STATE_REJECTED")
            self.assertTrue(self.said(task))
            self.assertEqual(self.state(self.get(task["id"])), "TASK_STATE_REJECTED")

    def test_work_lasts_until_canceled(self) -> None:
        new = self.send_and_return("lab-work-1")
        waiting = self.send("lab-ask-3")["task"]
        resumed = self.send_and_return("lab-work-2", taskId=waiting["id"])
        self.assertEqual(resumed["id"], waiting["id"])
        self.assertEqual(self.history(waiting["id"]), ["lab-ask-3", "lab-work-2"])
        for task in (new, resumed):
            # The reply itself, not only what `GetTask` says afterwards.
            self.assertEqual(self.state(task), "TASK_STATE_WORKING")
            self.assertEqual(self.state(self.get(task["id"])), "TASK_STATE_WORKING")
            self.assertEqual(self.state(self.cancel(task["id"])), "TASK_STATE_CANCELED")
        # A reply cannot show that the work never ends by itself.
        for current in (None, object()):
            with self.subTest(new_task=current is None):
                asyncio.run(self.assert_works_until_canceled(current))

    async def assert_works_until_canceled(self, current: object) -> None:
        """Runs `lab-work` here, and looks at what it waits for."""
        loop = asyncio.get_running_loop()
        waiting: asyncio.Future[None] = loop.create_future()

        async def forever(event: asyncio.Event) -> None:
            waiting.set_result(None)
            await loop.create_future()

        message = Message(
            message_id="lab-work-3", role=Role.ROLE_USER, parts=[Part(text="hello")]
        )
        context: Any = SimpleNamespace(
            message=message, task_id="t", context_id="c", current_task=current
        )
        events: list[Any] = []
        queue: Any = SimpleNamespace(
            enqueue_event=mock.AsyncMock(side_effect=events.append)
        )
        with (
            mock.patch.object(asyncio.Event, "wait", forever),
            mock.patch.object(loop, "call_at", wraps=loop.call_at) as timers,
        ):
            coroutine = LabExecutor(mock.Mock(), LabStore()).execute(context, queue)
            running = loop.create_task(coroutine)
            await asyncio.wait([running, waiting], return_when=asyncio.FIRST_COMPLETED)
        self.assertFalse(running.done(), "lab-work ended by itself")
        # Waiting on the event itself, with no timer that could end the wait.
        awaited: Any = coroutine.cr_await  # type: ignore[attr-defined]
        self.assertIs(awaited.cr_code, forever.__code__)
        timers.assert_not_called()
        self.assertEqual(
            [event.status.state for event in events], [TaskState.TASK_STATE_WORKING]
        )
        running.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await running

    def test_unknown_lab_prefix_fails_the_task(self) -> None:
        new = self.send("lab-nothing-1")["task"]
        waiting = self.send("lab-ask-4")["task"]
        failed = self.send("lab-nothing-2", taskId=waiting["id"])["task"]
        self.assertEqual(failed["id"], waiting["id"])
        self.assertEqual(self.history(waiting["id"]), ["lab-ask-4", "lab-nothing-2"])
        for task in (new, failed):
            self.assertEqual(self.state(task), "TASK_STATE_FAILED")
            for name in ("message", "ask", "reject", "work", "stream", "next"):
                self.assertIn(f"lab-{name}", self.said(task))

    def test_other_messages_reach_the_tck_executor(self) -> None:
        new = self.send("tck-complete-task-1")["task"]
        self.assertEqual(self.said(new), "Hello from TCK")
        # A `lab-` that does not start the messageId picks nothing.
        other = self.send("not-lab-ask")["task"]
        self.assertEqual(self.said(other), "Unhandled messageId prefix: not-lab-ask")
        waiting = self.send("lab-ask-5")["task"]
        completed = self.send("tck-complete-task-2", taskId=waiting["id"])["task"]
        self.assertEqual(completed["id"], waiting["id"])
        self.assertEqual(self.state(completed), "TASK_STATE_COMPLETED")
        self.assertEqual(self.said(completed), "Hello from TCK")
        canceled = self.send("lab-ask-6")["task"]
        self.assertEqual(self.state(self.cancel(canceled["id"])), "TASK_STATE_CANCELED")


class HeldStore(LabStore):
    """Holds back every `save` of a task that `holds` picks, until `release`."""

    def __init__(self, holds: Callable[[Task], bool]) -> None:
        super().__init__()
        self.holds = holds
        self.held = asyncio.Event()
        self.release = asyncio.Event()

    async def save(self, task: Task, context: ServerCallContext) -> None:
        if self.holds(task):
            self.held.set()
            await self.release.wait()
        await super().save(task, context)


def has_two_parts(task: Task) -> bool:
    return len(task.artifacts) == 1 and len(task.artifacts[0].parts) == 2


async def turns() -> None:
    """Lets everything that can run, run. It waits for no time."""
    for _ in range(TURNS):
        await asyncio.sleep(0)


async def soon(awaitable: Any) -> Any:
    """The result of `awaitable`; the limit only makes a hang a failure."""
    return await asyncio.wait_for(awaitable, LIMIT_S)


def request(message_id: str, **fields: Any) -> SendMessageRequest:
    message = Message(
        message_id=message_id,
        role=Role.ROLE_USER,
        parts=[Part(text="hello")],
        **fields,
    )
    return SendMessageRequest(message=message)


def seen(event: Any) -> Any:
    """What one event of a `lab-stream` stream says."""
    if isinstance(event, TaskArtifactUpdateEvent):
        artifact = event.artifact
        texts = [part.text for part in artifact.parts]
        return (artifact.artifact_id, texts, event.append, event.last_chunk)
    assert isinstance(event, Task | TaskStatusUpdateEvent), event
    kind = "task" if isinstance(event, Task) else "status"
    return (kind, TaskState.Name(event.status.state))


class LabStreamTest(unittest.IsolatedAsyncioTestCase):
    """`lab-stream` and `lab-next`; C1 with the SDK's handler in this process."""

    def use(self, store: LabStore) -> None:
        self.store = store
        self.context = ServerCallContext()
        self.handler = DefaultRequestHandler(
            agent_executor=LabExecutor(load_executor(), store),
            task_store=store,
            agent_card=build_card("http://127.0.0.1:1"),
        )

    async def settle(self, task_id: str, events: AsyncGenerator[Any, None]) -> None:
        """Ends what a failed test leaves: the SDK's loop could not close otherwise."""
        if isinstance(self.store, HeldStore):
            self.store.release.set()
        with contextlib.suppress(RuntimeError):  # an `anext` still runs
            await events.aclose()
        with contextlib.suppress(A2AError):  # the task has ended
            params = CancelTaskRequest(id=task_id)
            await soon(self.handler.on_cancel_task(params, self.context))
        await turns()

    async def start(self) -> tuple[str, AsyncGenerator[Any, None]]:
        """A `lab-stream` task that has sent its first piece, and its stream."""
        events = self.handler.on_message_send_stream(
            request("lab-stream-1"), self.context
        )

        first = [await soon(anext(events)) for _ in range(3)]
        self.addAsyncCleanup(self.settle, first[0].id, events)
        self.assertEqual(
            [seen(event) for event in first],
            [
                ("task", "TASK_STATE_SUBMITTED"),
                ("status", "TASK_STATE_WORKING"),
                ("answer", PIECES[:1], False, False),
            ],
        )
        return first[0].id, events

    def next_step(self, message_id: str, *task_ids: str) -> "asyncio.Task[str]":
        """Sends a `lab-next`; the result is what it was answered."""

        async def send() -> str:
            params = request(message_id, reference_task_ids=task_ids)
            answer = await self.handler.on_message_send(params, self.context)
            assert isinstance(answer, Message), answer
            self.assertEqual(answer.task_id, "")
            text: str = answer.parts[0].text
            return text

        return asyncio.create_task(send())

    async def get(self, task_id: str) -> Any:
        return await self.handler.on_get_task(GetTaskRequest(id=task_id), self.context)

    async def test_stream_waits_for_each_step(self) -> None:
        self.use(LabStore())
        task_id, events = await self.start()
        for number, last in ((1, False), (2, True)):
            following = asyncio.create_task(anext(events))
            await turns()
            self.assertFalse(following.done(), "a piece came with no lab-next")
            answer = self.next_step(f"lab-next-{number}", task_id)
            self.assertEqual(
                seen(await soon(following)), ("answer", [PIECES[number]], True, last)
            )
            if not last:
                self.assertEqual(await soon(answer), STEP)
        rest = [seen(event) async for event in events]
        self.assertEqual(rest, [("status", "TASK_STATE_COMPLETED")])
        self.assertEqual(await soon(answer), STEP)

    async def test_next_answers_after_the_step_is_saved(self) -> None:
        store = HeldStore(has_two_parts)
        self.use(store)
        task_id, events = await self.start()
        answer = self.next_step("lab-next-1", task_id)
        await soon(store.held.wait())
        await turns()
        self.assertFalse(answer.done(), "lab-next answered before the save")
        store.release.set()
        self.assertEqual(await soon(answer), STEP)
        task = await self.get(task_id)
        self.assertEqual([p.text for p in task.artifacts[0].parts], PIECES[:2])
        self.assertEqual(await soon(self.next_step("lab-next-2", task_id)), STEP)
        self.assertEqual(len([event async for event in events]), 3)

    async def test_last_next_answers_after_the_end_is_saved(self) -> None:
        store = HeldStore(
            lambda task: task.status.state == TaskState.TASK_STATE_COMPLETED
        )
        self.use(store)
        task_id, events = await self.start()
        self.assertEqual(await soon(self.next_step("lab-next-1", task_id)), STEP)
        answer = self.next_step("lab-next-2", task_id)
        await soon(store.held.wait())
        await turns()
        self.assertFalse(answer.done(), "lab-next answered before the save")
        store.release.set()
        self.assertEqual(await soon(answer), STEP)
        self.assertEqual(len([event async for event in events]), 3)

    async def test_next_moves_each_named_task_one_step(self) -> None:
        self.use(LabStore())
        one, _ = await self.start()
        other, _ = await self.start()
        answer = self.next_step("lab-next-1", one, one, other)
        self.assertEqual(await soon(answer), STEP)
        await turns()
        for task_id in (one, other):
            task = await self.get(task_id)
            self.assertEqual([p.text for p in task.artifacts[0].parts], PIECES[:2])
            self.assertEqual(task.status.state, TaskState.TASK_STATE_WORKING)

    async def test_next_without_a_step_to_take_says_so(self) -> None:
        store = HeldStore(has_two_parts)
        self.use(store)
        self.assertEqual(await soon(self.next_step("lab-next-0", "none")), NOTHING)
        task_id, events = await self.start()
        # Held, so that all three are waiting before the second step is taken.
        answers = [self.next_step(f"lab-next-{n}", task_id) for n in (1, 2, 3)]
        await soon(store.held.wait())
        await turns()
        store.release.set()
        self.assertEqual(
            sorted(await soon(asyncio.gather(*answers))), sorted([STEP, STEP, NOTHING])
        )
        self.assertEqual(len([event async for event in events]), 3)
        self.assertEqual(await soon(self.next_step("lab-next-4", task_id)), NOTHING)

    async def test_cancel_frees_a_waiting_next(self) -> None:
        store = HeldStore(has_two_parts)
        self.use(store)
        task_id, _ = await self.start()
        # One whose step is being saved, and one that is still in line.
        answers = [self.next_step(f"lab-next-{n}", task_id) for n in (1, 2)]
        await soon(store.held.wait())
        await turns()
        self.assertEqual([answer.done() for answer in answers], [False, False])
        params = CancelTaskRequest(id=task_id)
        cancel = asyncio.create_task(self.handler.on_cancel_task(params, self.context))
        self.assertEqual(await soon(asyncio.gather(*answers)), [NOTHING, NOTHING])
        store.release.set()
        canceled = await soon(cancel)
        assert canceled is not None
        self.assertEqual(canceled.status.state, TaskState.TASK_STATE_CANCELED)
        task = await self.get(task_id)
        self.assertEqual(task.status.state, TaskState.TASK_STATE_CANCELED)
        self.assertEqual(await soon(self.next_step("lab-next-3", task_id)), NOTHING)

    def test_dropped_stream_then_snapshot_then_new_events(self) -> None:
        agent = Launcher()
        self.addCleanup(agent.stop)

        def next_step(message_id: str, task_id: str) -> str:
            reply = send_message(agent.url, message_id, referenceTaskIds=[task_id])
            text: str = reply["result"]["message"]["parts"][0]["text"]
            return text

        def texts(parts: list[Any]) -> list[str]:
            return [part["text"] for part in parts]

        message = {
            "messageId": "lab-stream-1",
            "role": "ROLE_USER",
            "parts": [{"text": "hello"}],
        }
        params = {"message": message}
        with stream(agent.url, "SendStreamingMessage", params) as events:
            task_id = next(events)["result"]["task"]["id"]
            next(events)
            piece = next(events)["result"]["artifactUpdate"]
            self.assertEqual(texts(piece["artifact"]["parts"]), PIECES[:1])
        self.assertEqual(next_step("lab-next-1", task_id), STEP)
        with stream(agent.url, "SubscribeToTask", {"id": task_id}) as events:
            snapshot = next(events)["result"]["task"]
            self.assertEqual(snapshot["id"], task_id)
            self.assertEqual(snapshot["status"]["state"], "TASK_STATE_WORKING")
            [artifact] = snapshot["artifacts"]
            self.assertEqual(texts(artifact["parts"]), PIECES[:2])
            self.assertEqual(next_step("lab-next-2", task_id), STEP)
            rest = [event["result"] for event in events]
        self.assertEqual(
            [list(result) for result in rest], [["artifactUpdate"], ["statusUpdate"]]
        )
        last = rest[0]["artifactUpdate"]
        self.assertEqual(texts(last["artifact"]["parts"]), PIECES[2:])
        self.assertEqual((last["append"], last["lastChunk"]), (True, True))
        state = rest[1]["statusUpdate"]["status"]["state"]
        self.assertEqual(state, "TASK_STATE_COMPLETED")
        task = call(agent.url, "GetTask", {"id": task_id})["result"]
        [artifact] = task["artifacts"]
        self.assertEqual(artifact["artifactId"], "answer")
        self.assertEqual(texts(artifact["parts"]), PIECES)


if __name__ == "__main__":
    unittest.main()
