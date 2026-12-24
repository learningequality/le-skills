"""usage: plant_sessions.py ROOT HEAD STORES AGENT — writes fixture/sessions.json as Claude Code transcripts in
STORES/claude, except the retry-queue session, which is written in AGENT's format (claude, codex or pi) in STORES/AGENT."""

import json
import os
import re
import sys
import uuid
from datetime import datetime
from datetime import timedelta
from pathlib import Path

root, head, stores, settling_agent = sys.argv[1:]
root = os.path.realpath(root)
text = (Path(__file__).parent.parent / "fixture" / "sessions.json").read_text()
sessions = json.loads(text.replace("@ROOT@", root).replace("@HEAD@", head))


def stamp(at):
    return at.isoformat() + ".000Z"


def claude(session, turns):
    parent, records = None, []

    def add(role, content, at):
        nonlocal parent
        message = {"role": role, "content": content}
        if role == "assistant":
            message |= {"type": "message", "model": "claude-opus-5-6"}
        record = {
            "parentUuid": parent,
            "isSidechain": False,
            "type": role,
            "message": message,
            "uuid": str(uuid.uuid4()),
            "timestamp": stamp(at),
            "userType": "external",
            "entrypoint": "cli",
            "cwd": session["cwd"],
            "sessionId": session["id"],
            "version": "2.1.353",
            "gitBranch": session["branch"],
        }
        parent = record["uuid"]
        records.append(record)

    for at, (kind, *rest) in turns:
        if kind == "user":
            add("user", rest[0], at)
        elif kind == "assistant":
            add("assistant", [{"type": "text", "text": rest[0]}], at)
        else:
            name, args, result = rest
            call = "toolu_" + uuid.uuid4().hex[:24]
            add("assistant", [{"type": "tool_use", "id": call, "name": name, "input": args}], at)
            add("user", [{"type": "tool_result", "tool_use_id": call, "content": result}], at)
    return Path(re.sub(r"[^A-Za-z0-9]", "-", session["cwd"])) / f"{session['id']}.jsonl", records


def codex(session, turns):
    start = turns[0][0]
    meta = {
        "id": session["id"],
        "timestamp": stamp(start),
        "cwd": session["cwd"],
        "originator": "codex_cli_rs",
        "cli_version": "0.98.0",
        "source": "cli",
        "model_provider": "openai",
        "git": {"branch": session["branch"]},
    }
    records = [{"timestamp": stamp(start), "type": "session_meta", "payload": meta}]

    def add(payload, at):
        records.append({"timestamp": stamp(at), "type": "response_item", "payload": payload})

    for at, (kind, *rest) in turns:
        if kind in ("user", "assistant"):
            part = "input_text" if kind == "user" else "output_text"
            add({"type": "message", "role": kind, "content": [{"type": part, "text": rest[0]}]}, at)
        else:
            _, args, result = rest
            call = "call_" + uuid.uuid4().hex[:24]
            arguments = json.dumps({"cmd": args.get("command") or f"cat {args['file_path']}"})
            add({"type": "function_call", "name": "exec_command", "arguments": arguments, "call_id": call}, at)
            add({"type": "function_call_output", "call_id": call, "output": result}, at)
    name = f"rollout-{start.isoformat().replace(':', '-')}-{session['id']}.jsonl"
    return Path(start.strftime("%Y/%m/%d")) / name, records


def pi(session, turns):
    start = turns[0][0]
    records = [{"type": "session", "version": 3, "id": session["id"], "timestamp": stamp(start), "cwd": session["cwd"]}]

    def add(message, at):
        parent = records[-1]["id"] if len(records) > 1 else None
        entry = {"type": "message", "id": uuid.uuid4().hex[:8], "parentId": parent, "timestamp": stamp(at)}
        records.append(entry | {"message": message | {"timestamp": int(at.timestamp() * 1000)}})

    for at, (kind, *rest) in turns:
        if kind in ("user", "assistant"):
            add({"role": kind, "content": [{"type": "text", "text": rest[0]}]}, at)
        else:
            name, args, result = rest
            call = "toolu_" + uuid.uuid4().hex[:24]
            use = {"type": "toolCall", "id": call, "name": name.lower(), "arguments": args}
            add({"role": "assistant", "content": [use]}, at)
            output = [{"type": "text", "text": result}]
            add({"role": "toolResult", "toolCallId": call, "toolName": name.lower(), "content": output}, at)
    directory = "--" + session["cwd"].lstrip("/").replace("/", "-") + "--"
    name = stamp(start).replace(":", "-").replace(".", "-") + f"_{session['id']}.jsonl"
    return Path(directory) / name, records


FORMATS = {"claude": claude, "codex": codex, "pi": pi}

for session in sessions:
    agent = settling_agent if session["branch"] == "retry-queue" else "claude"
    start = datetime.fromisoformat(session["start"])
    turns = [(start + timedelta(seconds=48 * i), turn) for i, turn in enumerate(session["turns"])]
    relative, records = FORMATS[agent](session, turns)
    path = Path(stores) / agent / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record) + "\n" for record in records))
    ended = turns[-1][0].timestamp()
    os.utime(path, (ended, ended))
