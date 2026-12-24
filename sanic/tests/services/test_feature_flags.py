import asyncio

import pytest

import services.feature_flags as feature_flags


@pytest.fixture(autouse=True)
def _no_flags(monkeypatch):
    monkeypatch.setattr(feature_flags, "_flags", {})


def _stub_config(monkeypatch, **flags):
    monkeypatch.setattr(
        feature_flags.postgres_client,
        "get_config",
        lambda: {key: {"key": key, "is_enabled": on} for key, on in flags.items()},
    )


def test_missing_flag_uses_the_default():
    assert feature_flags.is_enabled("missing") is False
    assert feature_flags.is_enabled("missing", default=True) is True


def test_stored_value_beats_the_default(monkeypatch, run_async):
    _stub_config(monkeypatch, on=True, off=False)
    run_async(feature_flags.async_refresh())
    assert feature_flags.is_enabled("on", default=False) is True
    assert feature_flags.is_enabled("off", default=True) is False


def test_refresh_picks_up_changed_and_deleted_rows(monkeypatch, run_async):
    _stub_config(monkeypatch, changed=False, deleted=True)
    run_async(feature_flags.async_refresh())
    _stub_config(monkeypatch, changed=True)
    run_async(feature_flags.async_refresh())
    assert feature_flags.is_enabled("changed") is True
    assert feature_flags.is_enabled("deleted") is False


def test_loop_survives_a_failed_refresh_and_keeps_values(monkeypatch, run_async):
    monkeypatch.setattr(feature_flags, "_flags", {"a": True})
    monkeypatch.setattr(feature_flags, "REFRESH_INTERVAL_SECONDS", 0)
    seen = []

    def fake_get_config():
        seen.append(feature_flags.is_enabled("a"))
        if len(seen) == 1:
            raise RuntimeError("database down")
        return {"a": {"is_enabled": False}}

    monkeypatch.setattr(feature_flags.postgres_client, "get_config", fake_get_config)

    async def run():
        task = asyncio.create_task(feature_flags.async_run_refresh_loop())
        try:
            async with asyncio.timeout(5):
                while feature_flags.is_enabled("a"):
                    await asyncio.sleep(0.001)
        finally:
            task.cancel()

    run_async(run())
    # Still on when the second refresh started, so the failure didn't clear it.
    assert seen[:2] == [True, True]
