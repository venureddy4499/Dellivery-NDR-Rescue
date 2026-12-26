"""One encrypted document per case. IDs and the browser workspace index are public metadata."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import RLock
from time import time

from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()
folder = Path(os.getenv('DATA_DIR', 'data'))
folder.mkdir(exist_ok=True, parents=True)
secret = folder / 'storage.key'
if not os.getenv('STORAGE_KEY') and not secret.exists():
    with secret.open('xb') as stream:
        stream.write(Fernet.generate_key())
    secret.chmod(0o600)
cipher = Fernet(os.getenv('STORAGE_KEY') or secret.read_bytes())
db = folder / 'rescue.db'
locks = [RLock() for _ in range(64)]


def guard(identifier):
    return locks[hash(identifier) % len(locks)]


with closing(sqlite3.connect(db)) as con:
    con.execute('CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY, room TEXT, changed REAL, body BLOB)')


def save(c):
    encrypted = cipher.encrypt(json.dumps(c, ensure_ascii=False).encode())
    with closing(sqlite3.connect(db)) as con:
        con.execute('INSERT OR REPLACE INTO cases VALUES (?,?,?,?)', (c['id'], c['room'], time(), encrypted))
        con.commit()


def load(cid):
    with closing(sqlite3.connect(db)) as con:
        row = con.execute('SELECT body FROM cases WHERE id=?', (cid,)).fetchone()
    return json.loads(cipher.decrypt(row[0])) if row else None


def ids(room=None):
    with closing(sqlite3.connect(db)) as con:
        rows = con.execute('SELECT id FROM cases WHERE ? IS NULL OR room=? ORDER BY changed DESC', (room, room))
        return [r[0] for r in rows]
