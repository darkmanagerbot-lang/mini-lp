import os
import sqlite3
from contextlib import contextmanager
from mini_lp.config import DATABASE_URL, DEFAULT_PREFIX

class Database:
    def __init__(self):
        self.pg = bool(DATABASE_URL)
        if self.pg:
            import psycopg2
            self.driver = psycopg2
        else:
            self.path = os.getenv("SQLITE_PATH", "mini_lp.sqlite3")

    @contextmanager
    def connect(self):
        if self.pg:
            c = self.driver.connect(DATABASE_URL, sslmode="require")
        else:
            c = sqlite3.connect(self.path)
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def q(self, sql):
        return sql.replace("?", "%s") if self.pg else sql

    def initialize(self):
        ddl = [
            "CREATE TABLE IF NOT EXISTS settings(peer BIGINT PRIMARY KEY, prefix TEXT NOT NULL, trusted_prefix TEXT NOT NULL DEFAULT '!')",
            "CREATE TABLE IF NOT EXISTS trusted(peer BIGINT, uid BIGINT, PRIMARY KEY(peer,uid))",
            "CREATE TABLE IF NOT EXISTS ignored(peer BIGINT, uid BIGINT, PRIMARY KEY(peer,uid))",
            "CREATE TABLE IF NOT EXISTS templates(id INTEGER PRIMARY KEY AUTOINCREMENT, peer BIGINT, name TEXT, body TEXT, UNIQUE(peer,name))",
            "CREATE TABLE IF NOT EXISTS timers(id INTEGER PRIMARY KEY AUTOINCREMENT, peer BIGINT, body TEXT, due DOUBLE PRECISION, interval_sec DOUBLE PRECISION DEFAULT 0, active INTEGER DEFAULT 1)",
            "CREATE TABLE IF NOT EXISTS triggers(id INTEGER PRIMARY KEY AUTOINCREMENT, peer BIGINT, mode TEXT, needle TEXT, answer TEXT)",
            "CREATE TABLE IF NOT EXISTS saved_items(id INTEGER PRIMARY KEY AUTOINCREMENT, peer BIGINT, kind TEXT, name TEXT, body TEXT, UNIQUE(peer,kind,name))",
        ]
        if self.pg:
            ddl = [s.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY") for s in ddl]
        with self.connect() as c:
            cur = c.cursor()
            for s in ddl:
                cur.execute(s)
            cur.close()

    def get_prefix(self, peer):
        with self.connect() as c:
            cur = c.cursor()
            cur.execute(self.q("SELECT prefix FROM settings WHERE peer=?"), (peer,))
            r = cur.fetchone()
            cur.close()
            return r[0] if r else DEFAULT_PREFIX

    def set_prefix(self, peer, value):
        with self.connect() as c:
            cur = c.cursor()
            if self.pg:
                cur.execute("INSERT INTO settings(peer,prefix) VALUES(%s,%s) ON CONFLICT(peer) DO UPDATE SET prefix=EXCLUDED.prefix", (peer,value))
            else:
                cur.execute("INSERT INTO settings(peer,prefix) VALUES(?,?) ON CONFLICT(peer) DO UPDATE SET prefix=excluded.prefix", (peer,value))
            cur.close()

    def set_trusted_prefix(self, peer, value):
        with self.connect() as c:
            cur=c.cursor()
            if self.pg:
                cur.execute("INSERT INTO settings(peer,prefix,trusted_prefix) VALUES(%s,%s,%s) ON CONFLICT(peer) DO UPDATE SET trusted_prefix=EXCLUDED.trusted_prefix",(peer,self.get_prefix(peer),value))
            else:
                cur.execute("INSERT INTO settings(peer,prefix,trusted_prefix) VALUES(?,?,?) ON CONFLICT(peer) DO UPDATE SET trusted_prefix=excluded.trusted_prefix",(peer,self.get_prefix(peer),value))
            cur.close()

    def add_id(self, table, peer, uid):
        if table not in ("trusted","ignored"): raise ValueError("bad table")
        with self.connect() as c:
            cur=c.cursor()
            cur.execute(self.q(f"INSERT INTO {table}(peer,uid) VALUES(?,?) ON CONFLICT(peer,uid) DO NOTHING"),(peer,uid))
            cur.close()

    def remove_id(self, table, peer, uid):
        if table not in ("trusted","ignored"): raise ValueError("bad table")
        with self.connect() as c:
            cur=c.cursor()
            cur.execute(self.q(f"DELETE FROM {table} WHERE peer=? AND uid=?"),(peer,uid))
            cur.close()

    def list_ids(self, table, peer):
        if table not in ("trusted","ignored"): raise ValueError("bad table")
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q(f"SELECT uid FROM {table} WHERE peer=? ORDER BY uid"),(peer,))
            rows=cur.fetchall(); cur.close()
            return [x[0] for x in rows]

    def save_item(self, peer, kind, name, body):
        with self.connect() as c:
            cur=c.cursor()
            if self.pg:
                cur.execute("INSERT INTO saved_items(peer,kind,name,body) VALUES(%s,%s,%s,%s) ON CONFLICT(peer,kind,name) DO UPDATE SET body=EXCLUDED.body",(peer,kind,name,body))
            else:
                cur.execute("INSERT INTO saved_items(peer,kind,name,body) VALUES(?,?,?,?) ON CONFLICT(peer,kind,name) DO UPDATE SET body=excluded.body",(peer,kind,name,body))
            cur.close()

    def get_item(self, peer, kind, name):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("SELECT body FROM saved_items WHERE peer=? AND kind=? AND name=?"),(peer,kind,name))
            r=cur.fetchone(); cur.close(); return r[0] if r else None

    def list_items(self, peer, kind):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("SELECT name FROM saved_items WHERE peer=? AND kind=? ORDER BY name"),(peer,kind))
            r=cur.fetchall(); cur.close(); return [x[0] for x in r]

    def delete_item(self, peer, kind, name):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("DELETE FROM saved_items WHERE peer=? AND kind=? AND name=?"),(peer,kind,name))
            n=cur.rowcount; cur.close(); return n>0

    def add_timer(self, peer, body, due, interval=0):
        with self.connect() as c:
            cur=c.cursor()
            cur.execute(self.q("INSERT INTO timers(peer,body,due,interval_sec,active) VALUES(?,?,?,?,1)"),(peer,body,due,interval))
            cur.close()

    def timers_due(self, now):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("SELECT id,peer,body,due,interval_sec FROM timers WHERE active=1 AND due<=?"),(now,))
            r=cur.fetchall(); cur.close(); return r

    def update_timer(self, timer_id, due, active):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("UPDATE timers SET due=?,active=? WHERE id=?"),(due,active,timer_id)); cur.close()

    def list_timers(self, peer):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("SELECT id,body,due,interval_sec FROM timers WHERE peer=? AND active=1 ORDER BY due"),(peer,))
            r=cur.fetchall(); cur.close(); return r

    def stop_timers(self, peer):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("UPDATE timers SET active=0 WHERE peer=? AND active=1"),(peer,)); n=cur.rowcount; cur.close(); return n

    def delete_timer(self, peer, timer_id):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("UPDATE timers SET active=0 WHERE peer=? AND id=?"),(peer,timer_id)); n=cur.rowcount; cur.close(); return n>0

    def add_trigger(self, peer, mode, needle, answer):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("INSERT INTO triggers(peer,mode,needle,answer) VALUES(?,?,?,?)"),(peer,mode,needle,answer)); cur.close()

    def list_triggers(self, peer):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("SELECT id,mode,needle,answer FROM triggers WHERE peer=? ORDER BY id"),(peer,))
            r=cur.fetchall(); cur.close(); return r

    def delete_trigger(self, peer, trigger_id):
        with self.connect() as c:
            cur=c.cursor(); cur.execute(self.q("DELETE FROM triggers WHERE peer=? AND id=?"),(peer,trigger_id)); n=cur.rowcount; cur.close(); return n>0
