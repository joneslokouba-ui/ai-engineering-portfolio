from src.harness.memory import MemoryList, compact_history
from tests.conftest import FAKE_KEY


def test_memory_add_list_delete_and_redaction(tmp_path):
    mem = MemoryList(tmp_path / "mem.json")
    mem.add("Prefer short answers")
    mem.add(f"my key is {FAKE_KEY}")
    assert FAKE_KEY not in " ".join(mem.list())
    mem.delete(0)
    assert len(mem.list()) == 1


def test_memory_persists_across_instances(tmp_path):
    MemoryList(tmp_path / "mem.json").add("Prefer tables")
    assert MemoryList(tmp_path / "mem.json").list() == ["Prefer tables"]


def test_memory_context_empty_is_none():
    assert MemoryList().as_context() is None


def _conversation():
    return [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "first question about lithium"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "a", "type": "function", "function": {"name": "get_mineral", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "a", "name": "get_mineral", "content": "r1"},
        {"role": "assistant", "content": "answer 1"},
        {"role": "user", "content": "second"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "b", "type": "function", "function": {"name": "list_minerals", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "b", "name": "list_minerals", "content": "r2"},
        {"role": "assistant", "content": "answer 2"},
    ]


def test_compaction_keeps_system_and_recent_and_adds_summary():
    out = compact_history(_conversation(), keep_last=3)
    assert out[0]["content"] == "sys"
    assert out[1]["role"] == "system" and "Summary of earlier conversation" in out[1]["content"]
    assert out[-1]["content"] == "answer 2"
    assert "get_mineral x1" in out[1]["content"]


def test_compaction_never_orphans_a_tool_message():
    for keep in range(1, 8):
        out = compact_history(_conversation(), keep_last=keep)
        for i, m in enumerate(out):
            if m["role"] == "tool":
                assert out[i - 1].get("tool_calls"), f"orphan tool message with keep_last={keep}"


def test_compaction_noop_when_short():
    convo = _conversation()
    assert compact_history(convo, keep_last=50) == convo