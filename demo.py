from contextvault import Store

s = Store("demo.db")
rid = s.put(text="hello contextvault", tags=["demo"])
rec = s.get(rid)

print(rec)
