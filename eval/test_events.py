from shared import events


def test_log_and_read_events(tmp_path, monkeypatch):
    # Use a throwaway database so the test never touches the real one
    monkeypatch.setattr(events, "DB_PATH", tmp_path / "test.db")

    events.log_event("run-1", "titanx", "agent", "TOOL_CALL", step=1,
                     payload={"tool": "book_hall", "hall_id": "H2"})
    events.log_event("run-1", "titanx", "phoenix", "DUPLICATE_BLOCKED", step=2,
                     payload={"key": "conf-hall-001"})
    events.log_event("run-2", "baseline", "agent", "TOOL_CALL", step=1)

    run1 = events.get_events("run-1")
    assert len(run1) == 2
    assert run1[0]["type"] == "TOOL_CALL"
    assert run1[1]["payload"]["key"] == "conf-hall-001"

    assert events.count_events("DUPLICATE_BLOCKED") == 1
    assert events.count_events("DUPLICATE_BLOCKED", mode="baseline") == 0
    assert len(events.list_runs()) == 2