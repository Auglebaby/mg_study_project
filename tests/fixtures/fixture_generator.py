import hashlib, json
from datetime import datetime, timedelta

TABLES, PER_TABLE = 75, 50

def rid(t, i):
    return hashlib.sha256(f"{t}:{i}".encode()).hexdigest()[:24]

def _created(anchor, i):
    return anchor - timedelta(days=35) + timedelta(seconds=((i - 1) * 35 * 86400) // (PER_TABLE - 1))

def generate(tables, build, anchor):
    tables = list(tables)
    if len(tables) != TABLES:
        raise ValueError("need 75 tables")
    if not isinstance(anchor, datetime):
        raise ValueError("anchor must be datetime")
    seen_pk = set()
    for t, _name in enumerate(tables, 1):
        seen_ref = set()
        for i in range(1, PER_TABLE + 1):
            pk = rid(t, i)
            if pk in seen_pk:
                raise ValueError(f"duplicate pk {pk}")
            seen_pk.add(pk)
            owner, state, data, ref = build(t, i, rid)
            if not isinstance(owner, str) or len(owner) > 96:
                raise ValueError(f"bad owner at {(t, i)}")
            if not isinstance(state, str) or len(state) > 40:
                raise ValueError(f"bad state at {(t, i)}")
            if ref is not None:
                if not isinstance(ref, str) or len(ref) > 190:
                    raise ValueError(f"bad ref at {(t, i)}")
                if ref in seen_ref:
                    raise ValueError(f"duplicate ref at {(t, i)}")
                seen_ref.add(ref)
            if not isinstance(data, dict):
                raise ValueError(f"bad data at {(t, i)}")
            try:
                json.dumps(data, ensure_ascii=False, allow_nan=False)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"non-JSON data at {(t, i)}") from exc
            yield t, i, pk, owner, state, data, ref, _created(anchor, i) - timedelta(seconds=75-t)

def assert_counts(rows):
    rows = list(rows)
    assert len(rows) == TABLES * PER_TABLE, len(rows)
    for t in range(1, TABLES + 1):
        assert sorted(r[1] for r in rows if r[0] == t) == list(range(1, PER_TABLE + 1)), t
