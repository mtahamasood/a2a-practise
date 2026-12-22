"""Every frame of a recording of the real agent passes the schema check (phase 2 D5, C8)."""

import re
import signal
import socket
import unittest
from typing import Any

from labagent.__main__ import EXECUTOR
from labtap.frames import frames, read_trace
from labtap.schema import Schema
from tests.launcher import LIMIT_S, call, send_message
from tests.test_tap_e2e import CALLS, LABELS, Bed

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


if __name__ == "__main__":
    unittest.main()
