"""Every frame of a recording of the real agent passes the schema check.

Phase 2 D5, C8 for the calls; phase 3 C6 for the streams.
"""

import re
import signal
import socket
import unittest
from typing import Any

from labagent.__main__ import EXECUTOR
from labtap.frames import frames, read_trace
from labtap.schema import Schema
from tests.launcher import LIMIT_S, call, send_message, stream
from tests.test_tap_e2e import CALLS, LABELS, Bed, wait_until

# It sleeps 4 s (D5).
LEFT_OUT = "test-resubscribe-message-id"


def tck_prefixes() -> list[str]:
    """The prefixes in the TCK executor's source, so that a new one cannot be missed."""
    source = EXECUTOR.read_text()
    found = re.findall(r"message_id\.startswith\('([^']+)'\)", source)
    assert len(found) == source.count("startswith("), "a prefix in another form"
    assert LEFT_OUT in found
    return [prefix for prefix in found if prefix != LEFT_OUT]


def raw(port: int, sent: bytes) -> None:
    """For what `call` cannot send: the card, no `A2A-Version`, a stream."""
    with socket.create_connection(("127.0.0.1", port), LIMIT_S) as client:
        client.sendall(sent)
        while client.recv(65536):
            pass


def a_message(message_id: str, **fields: Any) -> dict[str, Any]:
    """The params of a send; `fields`, such as `taskId`, join the message."""
    message = {
        "messageId": message_id,
        "role": "ROLE_USER",
        "parts": [{"text": "hello"}],
        **fields,
    }
    return {"message": message}


def drain(url: str, method: str, params: dict[str, Any]) -> list[Any]:
    """Every event of a stream that ends by itself, or the reply that refuses it."""
    with stream(url, method, params) as events:
        return list(events)


def went(event: Any) -> tuple[str, str]:
    """An event's kind and, if it says one, its state."""
    [(kind, value)] = event["result"].items()
    return kind, value.get("status", {}).get("state", "")


class RecordedFramesTest(Bed):
    def test_every_behaviour_passes_the_schema(self) -> None:
        running = self.start()
        url = running.ready()
        for sent in CALLS:  # lesson 01's calls, then a stream
            raw(int(url.rsplit(":", 1)[1]), sent)

        def said(message_id: str) -> Any:
            return send_message(url, message_id)["result"]

        self.assertIn("message", said("lab-message-1"))
        for prefix, state in (
            ("lab-ask", "INPUT_REQUIRED"),
            ("lab-reject", "REJECTED"),
        ):
            status = said(f"{prefix}-1")["task"]["status"]
            self.assertEqual(status["state"], f"TASK_STATE_{state}")
        message = {
            "messageId": "lab-work-1",
            "role": "ROLE_USER",
            "parts": [{"text": "hello"}],
        }
        now = {"message": message, "configuration": {"returnImmediately": True}}
        work = call(url, "SendMessage", now)["result"]["task"]
        self.assertEqual(work["status"]["state"], "TASK_STATE_WORKING")
        replies = {p: send_message(url, f"{p}-1") for p in tck_prefixes()}
        errors = [prefix for prefix, reply in replies.items() if "error" in reply]
        self.assertEqual(len(errors), 3, errors)

        task = replies["tck-artifact-text"]["result"]["task"]
        got = call(url, "GetTask", {"id": task["id"]})["result"]
        self.assertEqual(got["id"], task["id"])
        ours = {"contextId": task["contextId"]}
        listed = call(url, "ListTasks", ours)["result"]["tasks"]
        self.assertEqual([found["id"] for found in listed], [task["id"]])
        with_them = {**ours, "includeArtifacts": True}
        listed = call(url, "ListTasks", with_them)["result"]["tasks"]
        self.assertTrue(listed[0]["artifacts"])
        none = call(url, "ListTasks", {"contextId": "none"})["result"]
        self.assertEqual(none["tasks"], [])
        ended = call(url, "CancelTask", {"id": work["id"]})["result"]
        self.assertEqual(ended["status"]["state"], "TASK_STATE_CANCELED")
        self.assertEqual(running.end(signal.SIGTERM), (0, ""))

        found = frames(read_trace(self.trace))
        self.assertEqual(Schema().check(found), [])
        # Nothing is missing: lesson 01 and the stream as recorded, then every call
        # above as a request and its reply.
        labels = [frame.label for frame in found]
        self.assertEqual(labels[: len(LABELS)], LABELS)
        calls = 4 + len(replies) + 5  # lab-, the TCK's, the task methods
        kinds = [frame.kind for frame in found[len(LABELS) :]]
        self.assertEqual(kinds, ["request", "reply"] * calls)


class RecordedStreamsTest(Bed):
    def two_waiting_streams(self, url: str) -> None:
        """One stream of each streaming method on a task that comes to wait."""
        asked = ("statusUpdate", "TASK_STATE_INPUT_REQUIRED")
        canceled = ("statusUpdate", "TASK_STATE_CANCELED")

        # The send's stream ends by itself, though the task has not ended.
        sent = drain(url, "SendStreamingMessage", a_message("lab-ask-stream"))
        self.assertEqual(
            [went(event) for event in sent],
            [("task", "TASK_STATE_SUBMITTED"), asked],
        )
        task_id = sent[0]["result"]["task"]["id"]
        task = call(url, "GetTask", {"id": task_id})["result"]
        self.assertEqual(task["status"]["state"], "TASK_STATE_INPUT_REQUIRED")

        # A subscription stays open: it gets what a later message brings about.
        with stream(url, "SubscribeToTask", {"id": task_id}) as events:
            self.assertEqual(went(next(events)), ("task", "TASK_STATE_INPUT_REQUIRED"))
            send_message(url, "lab-ask-again", taskId=task_id)
            self.assertEqual(went(next(events)), asked)
            call(url, "CancelTask", {"id": task_id})
            self.assertEqual([went(event) for event in events], [canceled])

    def test_two_streams_of_a_task_that_waits(self) -> None:
        running = self.start()
        self.two_waiting_streams(running.ready())

    def test_every_stream_passes_the_schema(self) -> None:
        running = self.start()
        url = running.ready()

        def sent(message_id: str) -> list[Any]:
            return drain(url, "SendStreamingMessage", a_message(message_id))

        def next_step(message_id: str, task_id: str) -> None:
            params = a_message(message_id, referenceTaskIds=[task_id])
            [event] = drain(url, "SendStreamingMessage", params)
            said = event["result"]["message"]["parts"][0]["text"]
            self.assertEqual(said, "One step further.")

        def to_first_piece(events: Any) -> str:
            task_id: str = next(events)["result"]["task"]["id"]
            next(events)
            self.assertIn("artifactUpdate", next(events)["result"])
            return task_id

        self.assertEqual([went(e) for e in sent("lab-message-1")], [("message", "")])
        self.assertEqual(went(sent("lab-reject-1")[-1])[1], "TASK_STATE_REJECTED")

        work = a_message("lab-work-1")
        with stream(url, "SendStreamingMessage", work) as events:
            first = next(events)
            self.assertEqual(went(first), ("task", "TASK_STATE_WORKING"))
            call(url, "CancelTask", {"id": first["result"]["task"]["id"]})
            self.assertEqual(
                [went(event) for event in events],
                [("statusUpdate", "TASK_STATE_CANCELED")],
            )

        whole = a_message("lab-stream-1")
        with stream(url, "SendStreamingMessage", whole) as events:
            task_id = to_first_piece(events)
            next_step("lab-next-1", task_id)
            next_step("lab-next-2", task_id)
            self.assertEqual(went(list(events)[-1])[1], "TASK_STATE_COMPLETED")

        dropped = a_message("lab-stream-2")
        with stream(url, "SendStreamingMessage", dropped) as events:
            task_id = to_first_piece(events)
        # The tap has seen the client leave before the agent is told to go on.
        cut = "SendStreamingMessage stream cut by client"
        wait_until(
            lambda: cut in [f.label for f in frames(read_trace(self.trace))],
        )
        next_step("lab-next-3", task_id)
        running_task = {"id": task_id}
        with stream(url, "SubscribeToTask", running_task) as events:
            self.assertEqual(went(next(events)), ("task", "TASK_STATE_WORKING"))
            next_step("lab-next-4", task_id)
            self.assertEqual(went(list(events)[-1])[1], "TASK_STATE_COMPLETED")

        for params, code in ((running_task, -32004), ({"id": "none"}, -32001)):
            [refused] = drain(url, "SubscribeToTask", params)
            self.assertEqual(refused["error"]["code"], code)

        replies = {p: sent(f"{p}-1") for p in tck_prefixes()}
        errors = [p for p, events in replies.items() if "error" in events[-1]]
        self.assertEqual(len(errors), 3, errors)

        self.two_waiting_streams(url)
        self.assertEqual(running.end(signal.SIGTERM), (0, ""))

        found = frames(read_trace(self.trace))
        self.assertEqual(Schema().check(found), [])
        # Nothing is missing: a stream for each request above, the two refusals aside.
        labels = [frame.label for frame in found]
        started = [label for label in labels if label.endswith(" stream start")]
        # lab-message, -reject, -work, two lab-stream, four lab-next, one
        # subscription to a running task, and the two of the waiting task.
        self.assertEqual(len(started), 12 + len(replies))
        self.assertEqual(labels.count(cut), 1)


if __name__ == "__main__":
    unittest.main()
