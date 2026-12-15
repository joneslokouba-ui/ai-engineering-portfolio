import pytest

from src.harness import llm as llm_module
from src.harness.llm import MAX_ATTEMPTS, GroqClient


class ApiError(Exception):
    def __init__(self, status_code):
        super().__init__(f"status {status_code}")
        self.status_code = status_code


class _Message:
    content = "ok"
    tool_calls = None


class _Choice:
    message = _Message()


class _Response:
    choices = [_Choice()]
    usage = None


class _Completions:
    def __init__(self, errors):
        self.errors = list(errors)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return _Response()


def make_client(errors):
    client = object.__new__(GroqClient)
    client.model, client.temperature = "test-model", 0.0
    completions = _Completions(errors)
    chat = type("Chat", (), {"completions": completions})()
    client._client = type("Fake", (), {"chat": chat})()
    return client, completions


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)


def test_retries_rate_limit_then_succeeds():
    client, completions = make_client([ApiError(429), ApiError(503)])
    assert client.chat([{"role": "user", "content": "hi"}], []).content == "ok"
    assert completions.calls == 3


def test_non_retryable_error_raises_immediately():
    client, completions = make_client([ApiError(401)])
    with pytest.raises(ApiError):
        client.chat([{"role": "user", "content": "hi"}], [])
    assert completions.calls == 1


def test_gives_up_after_max_attempts():
    client, completions = make_client([ApiError(429)] * 10)
    with pytest.raises(ApiError):
        client.chat([{"role": "user", "content": "hi"}], [])
    assert completions.calls == MAX_ATTEMPTS