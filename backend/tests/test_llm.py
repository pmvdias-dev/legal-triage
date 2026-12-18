import pytest
from botocore.exceptions import ClientError
from app import aws, llm


def test_parse_json_strips_fences():
    assert llm.parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_call_llm_json_retries_once(monkeypatch):
    outs = iter(["not json", '{"ok": true}'])
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: next(outs))
    assert llm.call_llm_json("s", "u", 10, "t") == {"ok": True}


def test_call_llm_json_gives_up(monkeypatch):
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: "still not json")
    with pytest.raises(ValueError):
        llm.call_llm_json("s", "u", 10, "t")


def test_retry_backoff_on_throttle(monkeypatch):
    monkeypatch.setattr(aws.time, "sleep", lambda s: None)
    n = {"c": 0}

    def fn():
        n["c"] += 1
        if n["c"] < 3:
            raise ClientError({"Error": {"Code": "ThrottlingException"}}, "Converse")
        return "ok"
    assert aws.retry(fn) == "ok" and n["c"] == 3


def test_retry_does_not_hide_access_denied():
    def fn():
        raise ClientError({"Error": {"Code": "AccessDeniedException"}}, "Converse")
    with pytest.raises(ClientError):
        aws.retry(fn)


def test_tool_loop_respects_step_limit_and_whitelist(monkeypatch):
    def fake_converse(**kw):
        return {"stopReason": "tool_use", "output": {"message": {"role": "assistant", "content": [
            {"toolUse": {"toolUseId": "1", "name": "evil_tool", "input": {}}}]}}}
    monkeypatch.setattr(llm, "converse", fake_converse)
    calls, text = llm.run_tool_agent("s", "u", {}, {"good": lambda: {}}, max_steps=3)
    assert len(calls) == 3 and "error" in calls[0]["output"] and "maximum" in text
