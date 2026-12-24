import services.feature_flags as feature_flags
from utils.feature_flag import feature_flag


def test_flag_is_checked_on_every_call(monkeypatch, run_async, response_json):
    calls = []

    @feature_flag("test.flag")
    async def handler(request, slug):
        calls.append((request, slug))
        return "response"

    monkeypatch.setattr(feature_flags, "_flags", {})
    response = run_async(handler("request", slug="a"))
    assert response.status == 503
    assert response.headers["Cache-Control"] == "no-store"
    assert response_json(response) == {"message": "This endpoint is currently disabled"}
    assert calls == []

    monkeypatch.setattr(feature_flags, "_flags", {"test.flag": True})
    assert run_async(handler("request", slug="a")) == "response"
    assert calls == [("request", "a")]

    monkeypatch.setattr(feature_flags, "_flags", {"test.flag": False})
    assert run_async(handler("request", slug="a")).status == 503
    assert len(calls) == 1


def test_default_applies_without_a_row(monkeypatch, run_async):
    @feature_flag("test.flag", default=True)
    async def handler(request):
        return "response"

    monkeypatch.setattr(feature_flags, "_flags", {})
    assert run_async(handler("request")) == "response"
