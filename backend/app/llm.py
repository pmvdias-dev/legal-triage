import json
import re
from contextvars import ContextVar

from . import aws
from .config import settings

# per-job token counter; jobs.run_job sets it, every call adds to it (feeds your cost table)
usage_var: ContextVar[dict | None] = ContextVar("usage", default=None)


def _add_usage(resp: dict) -> None:
    u = usage_var.get()
    if u is not None:
        u["calls"] += 1
        u["in"] += resp.get("usage", {}).get("inputTokens", 0)
        u["out"] += resp.get("usage", {}).get("outputTokens", 0)


def converse(**kw) -> dict:
    kw.setdefault("inferenceConfig", {"maxTokens": 1000, "temperature": 0})
    resp = aws.retry(lambda: aws.bedrock().converse(modelId=settings.BEDROCK_MODEL_ID, **kw))
    _add_usage(resp)
    return resp


def call_llm(system: str, user: str, max_tokens: int = 1000, images: list[dict] | None = None) -> str:
    content = [{"image": {"format": i["format"], "source": {"bytes": i["bytes"]}}} for i in images or []]
    content.append({"text": user})
    r = converse(system=[{"text": system}],
                 messages=[{"role": "user", "content": content}],
                 inferenceConfig={"maxTokens": max_tokens, "temperature": 0})
    return r["output"]["message"]["content"][0]["text"]


def parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    return json.loads(text)


def call_llm_json(system: str, user: str, max_tokens: int, who: str, images: list[dict] | None = None) -> dict:
    """Strict JSON. Retry once with a reminder; second failure raises (no silent defaults)."""
    raw = call_llm(system, user, max_tokens, images)
    try:
        return parse_json(raw)
    except json.JSONDecodeError:
        raw = call_llm(system, user + "\n\nReturn JSON only, no prose.", max_tokens, images)
        try:
            return parse_json(raw)
        except json.JSONDecodeError:
            raise ValueError(f"{who}: model did not return JSON: {raw[:300]!r}")


def run_tool_agent(system: str, user: str, tool_config: dict, dispatch: dict, max_steps: int):
    """Converse tool-use loop. The MODEL chooses tools; the step limit is enforced HERE, in Python.
    dispatch is a whitelist {tool_name: callable}; unknown names are refused. Returns (calls, final_text)."""
    msgs = [{"role": "user", "content": [{"text": user}]}]
    calls: list[dict] = []
    for _ in range(max_steps):
        r = converse(system=[{"text": system}], messages=msgs, toolConfig=tool_config,
                     inferenceConfig={"maxTokens": 800, "temperature": 0})
        msg = r["output"]["message"]
        msgs.append(msg)
        if r["stopReason"] != "tool_use":
            text = "".join(b.get("text", "") for b in msg["content"])
            return calls, text
        results = []
        for block in msg["content"]:
            if "toolUse" not in block:
                continue
            tu = block["toolUse"]
            try:
                if tu["name"] not in dispatch:
                    raise KeyError(f"unknown tool {tu['name']}")
                out = dispatch[tu["name"]](**(tu.get("input") or {}))
            except Exception as e:                       # tool failure is data for the model, not a crash
                out = {"error": str(e)[:300]}
            calls.append({"tool": tu["name"], "input": tu.get("input") or {}, "output": out})
            results.append({"toolResult": {"toolUseId": tu["toolUseId"], "content": [{"json": out}]}})
        msgs.append({"role": "user", "content": results})
    return calls, "stopped: maximum tool steps reached"
