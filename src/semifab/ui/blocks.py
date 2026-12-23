"""화면 블록을 만드는 작은 함수들. session.py 에 있던 것을 새 화면들이 같이 쓰도록 옮겼다."""

from __future__ import annotations


def row(id_, label, value, unit="", state=None, conf=None):
    return {"id": id_, "label": label, "value": value, "unit": unit, "state": state, "conf": conf}


def kv(title, rows):
    return {"type": "kv", "title": title, "rows": rows}


def table(id_, title, columns, rows):
    return {"type": "table", "id": id_, "title": title, "columns": columns, "rows": rows}


def controls(id_, title, items):
    return {"type": "controls", "id": id_, "title": title, "items": items}


def ctl(id_, label, enabled, arg=None, on=False):
    return {"id": id_, "label": label, "enabled": bool(enabled), "arg": arg, "on": on}
