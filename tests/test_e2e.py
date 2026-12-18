"""C5: the card, then every `messageId` prefix the TCK's executor defines, against a real agent."""

import ast
import json
import unittest
import uuid
from typing import Any

from tests.launcher import ROOT, Launcher, send_message

EXECUTOR = ROOT / "vendor" / "tck" / "sut" / "a2a-python" / "sut_agent.py"
OUTCOMES = ROOT / "tests" / "fixtures" / "prefix-outcomes.json"


def executor_prefixes() -> list[str]:
    """Every `message_id.startswith('...')` in the executor's source, in its order."""
    found = []
    for node in ast.walk(ast.parse(EXECUTOR.read_text())):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "startswith"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "message_id"
        ):
            argument = node.args[0]
            assert isinstance(argument, ast.Constant) and isinstance(
                argument.value, str
            )
            found.append(argument.value)
    return found


def outcome(reply: Any) -> dict[str, Any]:
    if "error" in reply:
        return {"error": reply["error"]["code"]}
    result = reply["result"]
    if "task" in result:
        return {"state": result["task"]["status"]["state"]}
    return {"message": [part.get("text") for part in result["message"]["parts"]]}


class ReferenceAgentTest(unittest.TestCase):
    def test_card_then_every_prefix(self) -> None:
        launcher = Launcher()
        self.addCleanup(launcher.stop)
        url = launcher.card()["supportedInterfaces"][0]["url"]
        prefixes = executor_prefixes()
        self.assertTrue(prefixes)
        outcomes = {
            prefix: outcome(send_message(url, f"{prefix}-{uuid.uuid4().hex}"))
            for prefix in prefixes
        }
        self.assertEqual(outcomes, json.loads(OUTCOMES.read_text()))


if __name__ == "__main__":
    unittest.main()
