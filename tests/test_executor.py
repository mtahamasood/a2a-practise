"""C1, C2: the lab executor's four behaviours, and what it leaves to the TCK's, on the real agent."""

import unittest
from typing import Any

from tests.launcher import Launcher, call, send_message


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

    def test_reject_ends_a_new_and_a_waiting_task(self) -> None:
        new = self.send("lab-reject-1")["task"]
        waiting = self.send("lab-ask-2")["task"]
        rejected = self.send("lab-reject-2", taskId=waiting["id"])["task"]
        self.assertEqual(rejected["id"], waiting["id"])
        for task in (new, rejected):
            self.assertEqual(self.state(task), "TASK_STATE_REJECTED")
            self.assertTrue(self.said(task))
            self.assertEqual(self.state(self.get(task["id"])), "TASK_STATE_REJECTED")

    def test_work_lasts_until_canceled(self) -> None:
        new = self.send_and_return("lab-work-1")
        waiting = self.send("lab-ask-3")["task"]
        resumed = self.send_and_return("lab-work-2", taskId=waiting["id"])
        self.assertEqual(resumed["id"], waiting["id"])
        for task in (new, resumed):
            # The reply itself, not only what `GetTask` says afterwards.
            self.assertEqual(self.state(task), "TASK_STATE_WORKING")
            self.assertEqual(self.state(self.get(task["id"])), "TASK_STATE_WORKING")
            self.assertEqual(self.state(self.cancel(task["id"])), "TASK_STATE_CANCELED")

    def test_unknown_lab_prefix_fails_the_task(self) -> None:
        new = self.send("lab-nothing-1")["task"]
        waiting = self.send("lab-ask-4")["task"]
        failed = self.send("lab-nothing-2", taskId=waiting["id"])["task"]
        self.assertEqual(failed["id"], waiting["id"])
        for task in (new, failed):
            self.assertEqual(self.state(task), "TASK_STATE_FAILED")
            for name in ("lab-message", "lab-ask", "lab-reject", "lab-work"):
                self.assertIn(name, self.said(task))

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


if __name__ == "__main__":
    unittest.main()
