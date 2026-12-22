"""A trace that holds only the card fetch fails a check (phase 1 D7, C11)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.traces import (
    ERROR,
    LAST_CHUNK,
    TAP,
    Made,
    card,
    chunk,
    event,
    get,
    message,
    post,
    reply,
    rpc,
    stream_head,
    task,
)

ROOT = Path(__file__).resolve().parents[1]
OTHER = "http://127.0.0.1:9996"


def run(text: str) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trace.jsonl"
        path.write_text(text)
        done = subprocess.run(
            [sys.executable, "-m", "labtap.check", str(path)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    assert done.stderr == "", done.stderr
    return done.returncode, done.stdout


def fetched(url: str = TAP) -> Made:
    return Made().client(get()).agent(card(url))


class CheckTest(unittest.TestCase):
    def fails(self, made: Made, *words: str) -> None:
        code, out = run(made.text())
        self.assertEqual((code, out.count("\n")), (1, 1), out)
        for word in ("check: ", *words):
            self.assertIn(word, out)

    def passes(self, made: Made) -> None:
        self.assertEqual(run(made.text()), (0, "check: ok\n"))

    def test_card_only_fails_and_names_both_urls(self) -> None:
        for url in (OTHER, TAP):
            with self.subTest(url):
                self.assertEqual(
                    run(fetched(url).text()),
                    (
                        1,
                        (
                            "check: only the card fetch was recorded; the card sends "
                            f"clients to {url}, and this tap is {TAP}\n"
                        ),
                    ),
                )

    def test_empty_trace_fails(self) -> None:
        self.fails(Made(), "nothing was recorded")
        for text in ("", "not a trace\n"):
            with self.subTest(text):
                code, out = run(text)
                self.assertEqual((code, out.count("\n")), (1, 1), out)
                self.assertIn("not a trace", out)

    def test_request_without_a_jsonrpc_reply_fails(self) -> None:
        cases = {
            "no reply": fetched().client(rpc()).add("stop"),
            "still open": fetched().client(rpc()),
            "text": fetched().client(rpc()).agent(reply(b"oops", "500 Error")),
            "other JSON": fetched().client(rpc()).agent(reply({"id": 1})),
            "not JSON-RPC": fetched().client(get("/x")).agent(reply(task())),
            "no jsonrpc member": fetched()
            .client(post(b'{"method": "SendMessage"}'))
            .agent(reply(task())),
            "empty stream": fetched()
            .client(rpc("SendStreamingMessage"))
            .agent(stream_head() + LAST_CHUNK),
        }
        for name, made in cases.items():
            with self.subTest(name):
                self.fails(made, "no JSON-RPC request got a result or an error")

    def test_card_naming_another_url_fails(self) -> None:
        for url in (OTHER, f"{TAP}/a2a", f"{TAP}?x=1", "https://127.0.0.1:9998"):
            with self.subTest(url):
                made = fetched(url).client(rpc()).agent(reply(task()))
                self.fails(made, f"sends clients to {url}, and this tap is {TAP}")
        second = Made().client(get()).agent(card(TAP, OTHER))
        second.client(rpc()).agent(reply(task()))
        self.fails(second, f"sends clients to {OTHER}, and this tap is {TAP}")
        extended = fetched().client(rpc("GetExtendedAgentCard"))
        extended.agent(reply({"result": {"supportedInterfaces": [{"url": OTHER}]}}))
        self.fails(extended, f"sends clients to {OTHER}, and this tap is {TAP}")
        for made, request in (
            (Made(), get()),
            (fetched(), rpc("GetExtendedAgentCard")),
        ):
            headers = ["Content-Encoding: gzip", "Content-Length: 2"]
            made.client(request, 1)
            made.agent(message("HTTP/1.1 200 OK", headers, b"xx"), 1)
            made.client(rpc(), 2).agent(reply(task()), 2)
            self.fails(
                made, "card on connection", "could not be read", "Content-Encoding"
            )
        for url in (f"{TAP}/", "http://localhost:9998", "http://localhost:9998/"):
            with self.subTest(url):
                self.passes(fetched(url).client(rpc()).agent(reply(task())))

    def test_unparsed_frame_fails(self) -> None:
        made = fetched().client(rpc()).agent(reply(task()))
        made.client(b"junk\r\n\r\n", conn=1)
        self.fails(made, "unparsed", "connection 1")

    def test_card_and_message_pass(self) -> None:
        made = fetched()
        made.client(rpc()).agent(reply(ERROR))
        made.client(rpc("SendMessage", "A2A-Version: 1.0")).agent(reply(task()))
        self.passes(made)
        streamed = Made().client(rpc("SendStreamingMessage"))
        streamed.agent(stream_head() + chunk(event(task())))
        self.passes(streamed)
        # A header line folded into the reply changes nothing.
        folded = message("HTTP/1.1 200 OK", ["X-a: 1", " 2", "Content-Length: 12"])
        self.passes(Made().client(rpc()).agent(folded + b'{"result":1}'))


if __name__ == "__main__":
    unittest.main()
