"""`python -m labtap.schema <trace>`: every frame against the pinned proto (phase 2 D5).

The proto is compiled into a descriptor pool of its own, not the SDK's: the check must not agree
with the agent by construction. A frame that cannot be checked is a fault.
"""

import argparse
import json
import re
import signal
import sys
import tempfile
from importlib import resources
from pathlib import Path
from typing import Any

from google.api import field_behavior_pb2
from google.protobuf import (
    descriptor_pb2,
    descriptor_pool,
    json_format,
    message_factory,
)
from grpc_tools import protoc

from labtap.answers import same
from labtap.frames import CARD_PATH, Frame
from labtap.printable import printable
from labtap.show import _once, read_frames

PROTO = Path(__file__).resolve().parents[1] / "vendor/spec/specification/a2a.proto"
# The one required list that may be empty: there is no other way to say no task matched.
MAY_BE_EMPTY = "lf.a2a.v1.ListTasksResponse.tasks"
_Field = descriptor_pb2.FieldDescriptorProto
# Either alphabet, padded or not; the parser drops what belongs to neither.
BASE64 = [
    re.compile(f"(?:{one}{{4}})*(?:{one}{{2}}(?:==)?|{one}{{3}}=?)?")
    for one in ("[A-Za-z0-9+/]", "[A-Za-z0-9_-]")
]
# The plain types of the proto, as JSON.
PLAIN: dict[int, tuple[type, str]] = {
    _Field.TYPE_STRING: (str, "a string"),
    _Field.TYPE_BYTES: (str, "a string"),
    _Field.TYPE_BOOL: (bool, "a boolean"),
    _Field.TYPE_INT32: (int, "an integer"),
}


def _compile(proto: Path) -> descriptor_pool.DescriptorPool:
    includes = [
        proto.parent,
        Path(field_behavior_pb2.__file__).parents[2],  # google/api/*.proto
        resources.files("grpc_tools") / "_proto",  # google/protobuf/*.proto
    ]
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory) / "descriptors"
        arguments = [
            "protoc",
            *(f"-I{include}" for include in includes),
            "--include_imports",
            f"--descriptor_set_out={out}",
            proto.name,
        ]
        if protoc.main(arguments):
            raise RuntimeError(f"protoc could not compile {proto}")
        files = descriptor_pb2.FileDescriptorSet.FromString(out.read_bytes())
    pool = descriptor_pool.DescriptorPool()
    for file in files.file:  # each after what it imports
        pool.Add(file)
    return pool


def _at(pointer: str, key: str | int) -> str:
    """A JSON pointer, one step further (RFC 6901)."""
    return f"{pointer}/{str(key).replace('~', '~0').replace('/', '~1')}"


def _required(field: Any) -> bool:
    behaviors = field.GetOptions().Extensions[field_behavior_pb2.field_behavior]
    return field_behavior_pb2.REQUIRED in behaviors


def _walk(kind: Any, value: Any, at: str, faults: list[str]) -> None:
    """The rules inside a message, the JSON beside its descriptor (C6)."""
    if kind.full_name == "google.protobuf.Value":
        return  # any JSON, `null` too
    if value is None:
        faults.append(f"{at}: null")
    elif kind.full_name == "google.protobuf.Timestamp":
        if not (isinstance(value, str) and value.endswith("Z")):
            faults.append(f"{at}: not a timestamp that ends in Z")
    elif not isinstance(value, dict):
        faults.append(f"{at}: not an object")
    elif kind.full_name != "google.protobuf.Struct":  # an object of any JSON
        _message(kind, value, at, faults)


def _message(kind: Any, value: dict[str, Any], at: str, faults: list[str]) -> None:
    fields = {field.json_name: field for field in kind.fields}
    for key in value:
        if key not in fields:
            faults.append(f"{_at(at, key)}: no such field in {kind.name}")
    for name, field in fields.items():
        if name not in value:
            if _required(field):
                faults.append(f"{_at(at, name)}: required")
        else:
            _field(field, value[name], _at(at, name), faults)
    for oneof in kind.oneofs:
        names = [field.json_name for field in oneof.fields]
        # An `optional` field is a oneof of its own, named `_<field>`.
        if not oneof.name.startswith("_") and len(value.keys() & set(names)) != 1:
            faults.append(f"{at or '/'}: not exactly one of {', '.join(names)}")


def _field(field: Any, value: Any, at: str, faults: list[str]) -> None:
    entry = field.message_type
    if entry and entry.GetOptions().map_entry:
        if not isinstance(value, dict):
            faults.append(f"{at}: not an object")
            return
        for key, inner in value.items():
            _one(entry.fields_by_name["value"], inner, _at(at, key), faults)
    elif not field.is_repeated:
        _one(field, value, at, faults)
    elif not isinstance(value, list):
        faults.append(f"{at}: not a list")
    elif not value and _required(field) and field.full_name != MAY_BE_EMPTY:
        faults.append(f"{at}: required and empty")
    else:
        for index, inner in enumerate(value):
            _one(field, inner, _at(at, index), faults)


def _one(field: Any, value: Any, at: str, faults: list[str]) -> None:
    if field.message_type:
        _walk(field.message_type, value, at, faults)
    elif value is None:
        faults.append(f"{at}: null")
    elif enum := field.enum_type:
        # In a list: the descriptor's own map fails on a lone surrogate.
        known = isinstance(value, str) and value in list(enum.values_by_name)
        if not known or value.endswith("_UNSPECIFIED"):
            faults.append(f"{at}: not a name of {enum.name}, or unspecified")
    elif field.type in PLAIN:
        expected, words = PLAIN[field.type]
        if type(value) is not expected:  # a bool is no integer
            faults.append(f"{at}: not {words}")
        elif isinstance(value, int) and not -(2**31) <= value < 2**31:
            faults.append(f"{at}: out of the range of int32")
        elif field.type == _Field.TYPE_BYTES and not any(
            alphabet.fullmatch(str(value)) for alphabet in BASE64
        ):
            faults.append(f"{at}: not base64")


def _error(value: Any, faults: list[str]) -> None:
    if not isinstance(value, dict):
        faults.append("/error: not an object")
        return
    if type(value.get("code")) is not int:
        faults.append("/error/code: not an integer")
    if not isinstance(value.get("message"), str):
        faults.append("/error/message: not a string")
    data = value.get("data", [])
    if not isinstance(data, list):
        faults.append("/error/data: not a list")
        return
    for index, detail in enumerate(data):
        if not (isinstance(detail, dict) and "@type" in detail):
            faults.append(f"/error/data/{index}: not an object with @type")


def _unended(frame: Frame) -> list[str]:
    """The fault of a stream whose last bytes are of an event that never ended."""
    return ["/: an unended event"] if frame.body else []


def _kind_of_request(frame: Frame) -> str:
    """`card`, `rpc` or `other`, by the request line."""
    words = frame.start_line.split()
    method, path = words[0], words[1].split("?")[0]
    if method == "GET" and path == CARD_PATH.decode():
        return "card"
    return "rpc" if method == "POST" and path == "/" else "other"


def _no_json(name: str) -> None:
    raise ValueError(f"{name} is no JSON")


def _refused(body: bytes) -> str:
    """Why a body that `json.loads` takes is still not checkable; "" if it is."""
    try:
        json.loads(body, object_pairs_hook=_once, parse_constant=_no_json)
    except ValueError as error:
        return str(error)
    return ""


class Schema:
    """The messages and methods of one proto file (C8)."""

    def __init__(self, proto: Path = PROTO) -> None:
        self.pool = _compile(proto)
        file = self.pool.FindFileByName(proto.name)
        self.card = file.message_types_by_name["AgentCard"]
        # A dict: the descriptor's own map fails on a lone surrogate.
        self.methods = dict(file.services_by_name["A2AService"].methods_by_name)

    def check(self, found: list[Frame]) -> list[str]:
        """One line for each fault, in the order of the frames."""
        if not found:
            return ["schema: no frames in the trace"]
        requests = {
            (frame.conn, frame.exchange): frame
            for frame in found
            if frame.kind == "request"
        }
        return [
            printable(f"frame {number}, {frame.label}: {fault}")
            for number, frame in enumerate(found, 1)
            for fault in self._frame(frame, requests.get((frame.conn, frame.exchange)))
        ]

    def _frame(self, frame: Frame, request: Frame | None) -> list[str]:
        """The envelope of one frame, and the message in it (C7)."""
        # Only the label tells an event with no data from one with empty data.
        no_data = frame.label.endswith(" event no data") and not frame.body
        if no_data or frame.kind == "stream start":
            return []
        if frame.kind == "stream end":
            return _unended(frame)
        # A client may leave a stream, and its events were checked one by one (phase 3
        # D3). After a half-close by the client the label cannot tell who cut (R30).
        if frame.kind == "cut" and frame.label.endswith(" stream cut by client"):
            return _unended(frame)
        if frame.kind not in ("request", "reply", "event"):
            return [f"/: cannot be checked: {frame.kind}"]
        if request is None:
            return ["/: no whole request to check it against"]
        asked = _kind_of_request(request)
        if asked == "card" and frame.kind == "request":
            return []
        if asked == "other":
            return ["/: cannot be checked: another path"]
        value = frame.json()
        if not isinstance(value, dict):
            return ["/: not a JSON object, or encoded"]
        if why := _refused(frame.body):
            return [f"/: {why}"]
        faults: list[str] = []
        if asked == "card":
            self._parsed(self.card, value, "", faults)
            return faults
        if value.get("jsonrpc") != "2.0":
            faults.append('/jsonrpc: not "2.0"')
        if frame.kind == "request":
            self._request(value, faults)
        else:
            self._reply(value, request.json(), faults)
        return faults

    def _method(self, request: Any) -> Any:
        name = request.get("method") if isinstance(request, dict) else None
        return self.methods.get(name) if isinstance(name, str) else None

    def _request(self, value: dict[str, Any], faults: list[str]) -> None:
        if type(value.get("id")) not in (str, int, float):
            faults.append("/id: no string or number")
        method = self._method(value)
        if method is None:
            faults.append("/method: the service has no such method")
        elif "params" not in value:
            faults.append("/params: required")
        else:
            self._parsed(method.input_type, value["params"], "/params", faults)

    def _reply(self, value: dict[str, Any], request: Any, faults: list[str]) -> None:
        sent = request.get("id") if isinstance(request, dict) else None
        got = value.get("id")
        if "id" not in value or not same(got, sent):
            faults.append("/id: not the id of the request")
        if ("result" in value) == ("error" in value):
            faults.append("/: not exactly one of result and error")
        if "error" in value:
            _error(value["error"], faults)
        if "result" in value:
            method = self._method(request)
            if method is None:
                faults.append("/result: no known method to check it against")
            else:
                self._parsed(method.output_type, value["result"], "/result", faults)

    def _parsed(self, kind: Any, value: Any, at: str, faults: list[str]) -> None:
        """The walk, then Google's parser for what the walk does not look at."""
        walked: list[str] = []
        _walk(kind, value, at, walked)
        # The parser stops at its first fault, which the walk may have named already.
        if not walked:
            message = message_factory.GetMessageClass(kind)()
            try:
                # No limit of its own on depth: D5 lets `metadata` hold any JSON.
                json_format.ParseDict(
                    value,
                    message,
                    descriptor_pool=self.pool,
                    max_recursion_depth=sys.maxsize,
                )
            except (json_format.ParseError, OverflowError) as error:
                walked.append(f"{at or '/'}: {error}")
            except RecursionError:
                walked.append(f"{at or '/'}: nested too deeply to check")
        faults += walked


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m labtap.schema")
    parser.add_argument("trace")
    _, found = read_frames("labtap.schema", parser.parse_args(argv).trace)
    if not PROTO.is_file():
        print(f"labtap.schema: no {PROTO}; run scripts/bootstrap.sh", file=sys.stderr)
        raise SystemExit(2)
    lines = Schema().check(found)
    if lines:
        print("\n".join(lines))
        raise SystemExit(1)
    print(f"schema: ok ({len(found)} frames)")


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` ends it without a word
    main()
