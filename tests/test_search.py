from contextvault import Store


def test_search_by_text(tmp_path):
    db = tmp_path / "test.db"
    s = Store(db)

    s.put(text="hello world", tags=["a"])
    s.put(text="another record", tags=["b"])

    results = s.search(text="hello")
    assert len(results) == 1
    assert results[0].text == "hello world"


def test_search_by_tags(tmp_path):
    db = tmp_path / "test.db"
    s = Store(db)

    s.put(text="one", tags=["x", "y"])
    s.put(text="two", tags=["x"])

    results = s.search(tags=["x", "y"])
    assert len(results) == 1
    assert results[0].text == "one"


def test_search_by_source(tmp_path):
    db = tmp_path / "test.db"
    s = Store(db)

    s.put(text="alpha", source="s1")
    s.put(text="beta", source="s2")

    results = s.search(source="s1")
    assert len(results) == 1
    assert results[0].text == "alpha"
