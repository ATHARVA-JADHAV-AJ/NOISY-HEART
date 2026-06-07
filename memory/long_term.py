import sqlite3
import os
from datetime import datetime
from config import MEMORY_DB


class LongTermMemory:
    def __init__(self):
        os.makedirs(os.path.dirname(MEMORY_DB),
                    exist_ok=True)
        self.conn = sqlite3.connect(
            MEMORY_DB, check_same_thread=False
        )
        self._init()

    def _init(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS facts (
            key TEXT PRIMARY KEY,
            value TEXT,
            category TEXT DEFAULT 'general',
            updated TEXT
        );
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            input TEXT, response TEXT,
            intent TEXT, ts TEXT
        );
        CREATE TABLE IF NOT EXISTS prefs (
            key TEXT PRIMARY KEY,
            value TEXT, updated TEXT
        );
        CREATE TABLE IF NOT EXISTS app_usage (
            app TEXT PRIMARY KEY,
            count INTEGER DEFAULT 0,
            last_used TEXT
        );
        """)
        self.conn.commit()

    def remember(self, key, value, category="general"):
        now = datetime.now().isoformat()
        self.conn.execute("""
        INSERT INTO facts(key,value,category,updated)
        VALUES(?,?,?,?)
        ON CONFLICT(key) DO UPDATE SET
          value=excluded.value, updated=excluded.updated
        """, (key, value, category, now))
        self.conn.commit()

    def recall(self, key):
        r = self.conn.execute(
            "SELECT value FROM facts WHERE key=?", (key,)
        ).fetchone()
        return r[0] if r else None

    def all_facts(self):
        rows = self.conn.execute(
            "SELECT key,value FROM facts "
            "ORDER BY updated DESC LIMIT 15"
        ).fetchall()
        return [{"key": r[0], "value": r[1]} for r in rows]

    def log(self, inp, resp, intent):
        self.conn.execute("""
        INSERT INTO history(input,response,intent,ts)
        VALUES(?,?,?,?)
        """, (inp, resp, intent,
              datetime.now().isoformat()))
        self.conn.commit()

    def log_app_use(self, app: str):
        now = datetime.now().isoformat()
        self.conn.execute("""
        INSERT INTO app_usage(app,count,last_used)
        VALUES(?,1,?)
        ON CONFLICT(app) DO UPDATE SET
          count=count+1, last_used=excluded.last_used
        """, (app, now))
        self.conn.commit()

    def top_apps(self, n=5) -> list:
        rows = self.conn.execute(
            "SELECT app FROM app_usage "
            "ORDER BY count DESC LIMIT ?", (n,)
        ).fetchall()
        return [r[0] for r in rows]

    def set_pref(self, key, value):
        now = datetime.now().isoformat()
        self.conn.execute("""
        INSERT INTO prefs(key,value,updated) VALUES(?,?,?)
        ON CONFLICT(key) DO UPDATE SET
          value=excluded.value, updated=excluded.updated
        """, (key, value, now))
        self.conn.commit()

    def get_pref(self, key):
        r = self.conn.execute(
            "SELECT value FROM prefs WHERE key=?", (key,)
        ).fetchone()
        return r[0] if r else None

    def context_summary(self) -> str:
        facts = self.all_facts()
        apps  = self.top_apps()
        lines = [f"- {f['key']}: {f['value']}"
                 for f in facts]
        s = ""
        if lines:
            s += "Memory:\n" + "\n".join(lines) + "\n"
        if apps:
            s += "Frequently used: " + ", ".join(apps)
        return s or "No memory yet."