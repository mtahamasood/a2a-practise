# Phase 2 review: the code

- Reviewer: independent adversarial reviewer (Opus); did not build the code. Date: 2026-12-23
- Commit reviewed: `cc511d6`; scope: `git diff 41f246d..cc511d6 -- labagent labtap tests scripts`
- Contract: phase 2 `requirements.md` D1-D5, `validation.md` C1-C8 and section E; phase 1 D3, D5, D6;
  `tech-stack.md`; the pinned `a2a.proto` and `docs/specification.md`

## What I ran

- About 110 made-up frames through `Schema().check`, and 9,000 random edits of four good calls (crashes only).
- `labtap --agent` on port 9910: 60 `lab-work` tasks and 30 resumed ones, each canceled at once; the
  behaviours as streams; a blocking `lab-work` canceled from elsewhere; `labtap.schema` on it: 600 frames, ok.
- 27 single-edit mutants on a copy: 16 killed. The changed test modules, 55 tests: all pass.
- A trial fix of P1-P3 on a copy: every input below is named, 3,000 edits give no crash, and
  `test_schema` and the 600 real frames still pass.

## Counts

Major: 3. Minor: 9.

## Major

### P1 — Text that is not base64 passes as `raw`

- **Where:** `labtap/schema.py:29-35` (`PLAIN`: "the parser checks ranges and bytes") and `:134-137`.
- **Contract:** D5: Google's parser checks "types, ranges, bytes".
- **Input:** a part `{"raw": "!!!!"}`, or `"not base64 at all"`, or `"aG!k"`. **Happens:** `schema: ok`.
  Of the bad values I tried, only those with 4n+1 letters are seen. The parser decodes with
  `urlsafe_b64decode`, which drops every character outside the alphabet.
- **Should:** `/params/message/parts/0/raw: not base64`.
- **Fix (4 lines, tried):** in `_one`, for `TYPE_BYTES`, match the whole string against both base64 alphabets
  with optional padding. **Test:** no case has a `raw` field; add `"!!!!"`, `"a"`, and `"aGk="`, `"-_-_"` as good.

### P2 — Some inputs end the check in a traceback, with no verdict on any frame

- **Where:** `labtap/schema.py:258-263` (only `ParseError` is caught); `:131` and `:224` (descriptor maps).
- **Contract:** D5: one line per fault. The traceback's exit 1 looks like "faults found".
- **Input and result:** each body is read by `json.loads`, so it reaches the check.

  ```text
  "metadata": {"k": 1000...0}  (400 zeros)   OverflowError: int too large to convert to float
  "method": "\ud800"                         SystemError: <method 'get' of '..._ByNameMap' ...>
  "role": "\ud800", "state": "\ud800"        SystemError, or an AttributeError a little later
  ```

- **Should:** one line for that frame; the other frames are still checked. Today stdout is empty.
- **Fix (3 lines, tried):** catch `OverflowError` too; keep the methods in a plain `dict`, and look an enum
  name up in a plain `list`. **Test:** the three inputs.

### P3 — A body that is not JSON, or that repeats a key, is `ok`

- **Where:** `labtap/schema.py:207` (`frame.json()` is Python's lenient `json.loads`).
- **Contract:** D5: "not JSON" is a fault; "a frame that could not be checked must not look checked".
- **Input:** each of these gives `schema: ok`.

  ```text
  "parts": [{"data": {"score": NaN}}]                       (also Infinity)
  {"jsonrpc":"2.0","id":1,"result":5,"result":{"task":...}}
  "method": "Nope", "method": "SendMessage"
  ```

  `NaN` is likely: Python's `json.dumps` writes it by default, and it is not JSON. Of a repeated key only
  the last value is checked. Google's text parser refuses one, but it is given a dict that has lost the first.
- **Should:** `/: NaN is no JSON`, `/: a repeated key`.
- **Fix (about 12 lines, tried):** read the body once more with a `parse_constant` that raises and the
  `_once` hook of `show.py` (phase 1's V9). **Test:** a `NaN` in `data`; a reply with two `result` keys.

## Minor

- **P4 — An event can hide behind the label `no data`.** `labtap/schema.py:193`. Input: the event
  `{"jsonrpc":"9","id":77,"result":{"no data":1}}`; its label ends in `event no data`, so it passes
  unchecked. Should: its faults. Fix: add `and not frame.body`. Test: this event.
- **P5 — Deep `metadata` is named as faulty.** `labtap/schema.py:261`. 49 nested lists in one key: `Message
  too deep. Max recursion depth is 100`; 48 pass. D5 says "any JSON". Fix: one line in D5 that names the
  limit (real protobuf parsers have one), or a larger `max_recursion_depth`.
- **P6 — A walk fault hides another one that only the parser sees.** `labtap/schema.py:258`. `GetTask` with
  `"historyLength": 2**40, "x": 1` prints only `/params/x`. D5 leaves out only a fault "that the walk has
  named". The exit code is right. Fix: check the `int32` range in `_one` (2 lines).
- **P7 — Ids 1 and 1.0 count as different.** `labtap/schema.py:240`. They are one JSON number, and
  `labtap.answers.same` says so. Fix: `not same(got, sent)`; `true` and `"1"` still differ from 1.
- **P8 — `labtap.schema <trace> | head -1` ends in a `BrokenPipeError` traceback** (4,000 faulty frames).
  `labtap/schema.py:273`. Phase 1's V12 again. Fix: the `SIGPIPE` line of `show.py`.
- **P9 — Without the `vendor/spec` submodule: a traceback and exit 1.** `labtap/schema.py:55`. Should: one
  line that names `scripts/bootstrap.sh`, and exit 2. Fix: 3 lines in `main`.
- **P10 — `labtap.value` prints `NaN` or `Infinity`** (for `1e999`) and exits 0. `labtap/value.py:29`. D4:
  "anything else as JSON". Fix: `allow_nan=False`, and its `ValueError` as the one-line exit 1.
- **P11 — No test sees a `lab-work` that stops working.** `tests/test_executor.py:77`. With `return` in place of
  `await asyncio.Event().wait()`, or with `sleep(3)` and then `complete()`, `test_executor` passes. D1: it
  "works until it is canceled". With `return`, C2's exit test has no open work either. The code is right today
  (seen on a blocking call). Fix, as `validation.md` proposes: run `execute` in the test's process
  with a stand-in for `asyncio.Event`; assert that `wait` was called and that nothing followed `WORKING`.
- **P12 — Five more mutants survive.**
  - `labagent/executor.py`: `lab-ask`, `lab-reject` and an unknown prefix send a new Task over one that
    exists. D1 forbids it, and the client's `lab-reject` message then goes missing from `history`. Fix: assert
    that `history` holds it.
  - `labtap/schema.py`: a reply to half a request gives no fault (C7). Fix: that, as an unchecked frame.
  - `labtap/schema.py`: a POST to any path, any method on `/`, and any method on the card's path are taken
    as checkable (three mutants). Only `GET /x` is tested. Fix: add `POST /v1`, `PUT /` and `HEAD` of the card.

The other four survivors change no result: the cancel written out in `LabExecutor`, the bytes row of `PLAIN`,
the test for a missing reply id, and D5's exception by its short name.

## What held up

- D1: 90 of 90 tasks said `WORKING`, then `CANCELED`; streams too. `lab-message` keeps a given `contextId`.
- D2, D3: `_outcome` changes only for a string at `status.state` or a list at `tasks`; `#0`, a number with no
  frame, and a plain note that no frame needs are listed. Phase 1's tests of labels and notes pass.
- D4: the last frame wins; a bad pointer, label or index gives one line and exit 1; control characters are escaped.
- D5: batches; `params` as a list or `null`; ids `null`, `false`, `{}`, `[]`; an event with another id; nested
  oneofs; `null` in a map; a bare list in `SecurityRequirement`; bad dates; surrogates in plain strings.
- The mutations of C1, C3, C4, C5 and C7 were killed, and C6's "accept every empty list".
- No new or changed test sleeps. No rule is looser than D5 allows. No code beyond the spec that is worth cutting.

D5 does not name these, and they pass: `SendMessage` answered by a stream, `SendStreamingMessage` by plain
JSON, a card with HTTP 500, extra members beside `result`, a UTF-16 body, the date `2026-1-1T0:0:0Z`.

## Not covered

- Lesson 02 and its files, the whole gate, the TCK (G5), and Mermaid drawing.
- The mutations of C2 and C8, and C6's "Google's parser alone": the tests were read, the mutants not run.

## After the review

All 12 findings are fixed: P1 to P9 and the schema part of P12 in `b06bc9a`, P10, P11 and the executor
part of P12 in `30f0948`. The two limits that remain are decision 9 in `decisions-phase-02.md`.
