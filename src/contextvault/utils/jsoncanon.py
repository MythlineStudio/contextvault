import json


def dumps(obj) -> str:
    return json.dumps(obj or {}, sort_keys=True, separators=(",", ":"))
