from contextvault import Store


def test_put_and_get_roundtrip(tmp_path):
    db_path = tmp_path / "test.db"
    store = Store(db_path)

    rid = store.put(
        text="test record",
        metadata={"a": 1},
        tags=["x", "y"],
        source="unit-test",
        external_ref="ref-123",
    )

    rec = store.get(rid)

    assert rec is not None
    assert rec.id == rid
    assert rec.text == "test record"
    assert rec.metadata == {"a": 1}
    assert rec.tags == ["x", "y"]
    assert rec.source == "unit-test"
    assert rec.external_ref == "ref-123"


def test_get_missing_returns_none(tmp_path):
    db_path = tmp_path / "test.db"
    store = Store(db_path)

    rec = store.get("does-not-exist")
    assert rec is None
