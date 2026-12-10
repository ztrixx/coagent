"""Data-only provider catalogue and streaming adapters for native APIs."""
import json
from pathlib import Path
from urllib.parse import urlsplit

from . import transport
from .store import atomic_text, read_object

CATALOG_URL = "https://models.dev/api.json"
PROTOCOLS = ("chat", "responses", "anthropic")
COMPATIBLE = {
    "@ai-sdk/openai-compatible": "chat",
    "@ai-sdk/openai": "chat",
    "@ai-sdk/anthropic": "anthropic",
}


def entries(local: Path) -> dict:
    data = read_object(local)
    data.update(read_object(Path(__file__).with_name("providers.json")))
    data.update(read_object(local.with_name("providers.local.json")))
    return data


def refresh(local: Path) -> int:
    response = transport.request(CATALOG_URL, headers={"Accept": "application/json", "User-Agent": "coagent"})
    if response.status_code != 200:
        response.close()
        raise ValueError(f"Каталог недоступен: HTTP {response.status_code}")
    imported = {}
    for name, row in response.json().items():
        if not isinstance(row, dict) or row.get("npm") not in COMPATIBLE:
            continue
        url = row.get("api")
        if not isinstance(url, str):
            continue
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            continue
        imported[name] = {"url": url.rstrip("/"), "protocol": COMPATIBLE[row["npm"]],
                          "name": str(row.get("name", name)), "models": sorted(row.get("models", {}))}
    if not imported:
        raise ValueError("Каталог не содержит совместимых адресов.")
    atomic_text(local, json.dumps(imported, ensure_ascii=False))
    return len(imported)


def prepare(protocol: str, draft: dict, *, plan: bool = False) -> tuple[str, dict]:
    if protocol == "chat":
        return "/chat/completions", draft
    tools = [tool["function"] for tool in draft.get("tools", [])]
    messages = draft["messages"]
    instructions = "\n".join(msg["content"] for msg in messages if msg["role"] == "system")
    body = {"model": draft["model"], "stream": True}
    items = []
    if protocol == "responses":
        body.update(input=items, instructions=instructions, max_output_tokens=draft["max_tokens"], store=False)
        for msg in messages:
            role, content = msg["role"], msg.get("content", "")
            if role == "tool":
                items.append({"type": "function_call_output", "call_id": msg["tool_call_id"], "output": content})
            elif role != "system":
                if content:
                    items.append({"role": role, "content": content})
                for call in msg.get("tool_calls", []):
                    item = {"type": "function_call", "call_id": call["id"], **call["function"]}
                    if plan:
                        item["namespace"] = "coagent"
                    items.append(item)
        if tools:
            body["tools"] = [{"type": "function", **tool} for tool in tools]
        if plan:
            body.pop("max_output_tokens", None)
            request_tools = body.get("tools")
            if request_tools:
                body["tools"] = [{"type": "namespace", "name": "coagent",
                                  "description": "Local coagent tools", "tools": request_tools}]
        if draft.get("reasoning_effort"):
            body["reasoning"] = {"effort": draft["reasoning_effort"]}
        return "/responses", body

    body.update(messages=items, system=instructions, max_tokens=draft["max_tokens"])
    for msg in messages:
        role, content = msg["role"], msg.get("content", "")
        if role == "system":
            continue
        if role == "tool":
            role = "user"
            blocks = [{"type": "tool_result", "tool_use_id": msg["tool_call_id"], "content": content}]
        else:
            blocks = [{"type": "text", "text": content}] if content else []
            blocks.extend({"type": "tool_use", "id": call["id"], "name": call["function"]["name"],
                           "input": json.loads(call["function"]["arguments"] or "{}")}
                          for call in msg.get("tool_calls", []))
        if items and items[-1]["role"] == role:
            items[-1]["content"].extend(blocks)
        elif blocks:
            items.append({"role": role, "content": blocks})
    if tools:
        body["tools"] = [{"name": tool["name"], "description": tool["description"],
                         "input_schema": tool["parameters"]} for tool in tools]
    return "/messages", body


def chunks(protocol: str, lines):
    if protocol == "chat":
        yield from lines
        return
    usage = {}
    calls = False
    anthropic_finish = None
    for line in lines:
        if not line.startswith("data:"):
            continue
        event = json.loads(line[5:])
        kind = event.get("type")
        delta = {}
        finish = None
        if kind in ("error", "response.failed", "response.incomplete"):
            yield "data: " + json.dumps({"error": event})
            return
        if protocol == "responses":
            item = event.get("item", {})
            if kind == "response.output_text.delta":
                delta["content"] = event["delta"]
            elif kind == "response.output_item.added" and item.get("type") == "function_call":
                calls = True
                delta["tool_calls"] = [{"index": event["output_index"], "id": item["call_id"],
                                        "function": {"name": item["name"], "arguments": item.get("arguments", "")}}]
            elif kind == "response.function_call_arguments.delta":
                delta["tool_calls"] = [{"index": event["output_index"], "function": {"arguments": event["delta"]}}]
            elif kind == "response.completed":
                finish = "tool_calls" if calls else "stop"
                usage = event["response"].get("usage") or {}
        else:
            block = event.get("content_block", {})
            change = event.get("delta", {})
            if kind == "message_start":
                usage.update(event["message"].get("usage") or {})
            elif kind == "content_block_start" and block.get("type") == "tool_use":
                calls = True
                delta["tool_calls"] = [{"index": event["index"], "id": block["id"],
                                        "function": {"name": block["name"], "arguments": ""}}]
            elif kind == "content_block_delta":
                if change.get("type") == "text_delta":
                    delta["content"] = change["text"]
                elif change.get("type") == "input_json_delta":
                    delta["tool_calls"] = [{"index": event["index"], "function": {"arguments": change["partial_json"]}}]
            elif kind == "message_delta":
                usage.update(event.get("usage") or {})
                anthropic_finish = change.get("stop_reason")
            elif kind == "message_stop":
                if anthropic_finish in ("end_turn", "stop_sequence", "tool_use"):
                    finish = "tool_calls" if calls else "stop"
                else:
                    finish = anthropic_finish or "incomplete"
        if delta or finish:
            chunk = {"choices": [{"delta": delta, "finish_reason": finish}]}
            if finish and "output_tokens" in usage:
                chunk["usage"] = {"prompt_tokens": usage.get("input_tokens", 0), "completion_tokens": usage["output_tokens"]}
            yield "data: " + json.dumps(chunk)
        if finish:
            return
