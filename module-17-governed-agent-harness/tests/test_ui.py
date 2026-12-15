from src.harness.trace import Trace
from src.harness.ui import build_harness, count_requests, trace_rows
from tests.fakes import ScriptedLLM, call, reply

ACTION = {"mineral": "Cobalt", "action": "monitor_only", "rationale": "test"}


def test_approval_follows_the_policy_at_request_time(data_dir, action_log):
    policy = {"approve": False}
    llm = ScriptedLLM([call("propose_sourcing_action", ACTION), reply("declined"),
                       call("propose_sourcing_action", ACTION, "c2"), reply("recorded")])
    harness = build_harness(llm, data_dir, action_log, approve=lambda: policy["approve"])
    harness.run("first")
    assert action_log == []
    policy["approve"] = True  # the user flips the sidebar choice between messages
    harness.run("second")
    assert len(action_log) == 1


def test_count_requests_counts_model_calls_and_errors():
    events = [{"type": "llm_call"}, {"type": "tool_executed"}, {"type": "llm_call"}, {"type": "llm_error"}]
    assert count_requests(events) == 3


def test_trace_rows_are_plain_language():
    trace = Trace()
    trace.add("llm_call", 1, tool_calls=["read_note"])
    trace.add("tool_blocked", 1, tool="read_note", rule="sensitive_path")
    trace.add("tool_approval", 2, tool="propose_sourcing_action", approved=False)
    trace.add("output_sanitized", 2, tool="read_note", rules=["kv_secret"])
    trace.add("final", 3)
    rows = trace_rows(trace.events)
    assert rows[0] == {"step": 1, "event": "model", "detail": "asked for: read_note"}
    assert rows[1]["event"] == "BLOCKED" and "sensitive_path" in rows[1]["detail"]
    assert "declined" in rows[2]["detail"] and "kv_secret" in rows[3]["detail"]
    assert rows[4]["event"] == "final"