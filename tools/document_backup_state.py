"""Compare every exported SQLite field independently of insertion order."""
import hashlib
import json

TABLES = ('recipes', 'meals', 'pantry', 'shopping', 'templates', 'plans')

def backup_fingerprint(database):
    state = {}
    for table in TABLES:
        columns = [row[1] for row in database.execute('PRAGMA table_info("' + table + '")')]
        if not columns:
            raise ValueError('Missing exported table: ' + table)
        rows = [list(row) for row in database.execute('SELECT * FROM "' + table + '"')]
        rows.sort(key=lambda row: json.dumps(row, ensure_ascii=False, separators=(',', ':')))
        state[table] = dict(columns=columns, rows=rows)
    raw = json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()
