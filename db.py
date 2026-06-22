"""SQLite 資料層（Phase 1）。上線 Phase 2 再換 Postgres。"""
import sqlite3, os, json

DB_PATH = os.environ.get("DB_PATH") or os.path.join(os.path.dirname(__file__), "chesscoach.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS games(
  id TEXT PRIMARY KEY, source TEXT, played_at INT, color TEXT, result TEXT,
  my_elo INT, opp TEXT, opp_elo INT, eco TEXT, url TEXT, pgn TEXT,
  accuracy REAL, avg_cpl INT, quality TEXT, analyzed INT DEFAULT 0
);
CREATE TABLE IF NOT EXISTS mistakes(
  id INTEGER PRIMARY KEY AUTOINCREMENT, game_id TEXT, movenum INT,
  cat TEXT, category TEXT, loss INT, before_ev REAL, after_ev REAL,
  actual TEXT, best TEXT, fen TEXT
);
CREATE TABLE IF NOT EXISTS rules(
  id TEXT PRIMARY KEY, title TEXT, category TEXT, solution TEXT,
  status TEXT, created_at INT, clean_streak INT DEFAULT 0,
  times_seen INT DEFAULT 1, last_game TEXT, lesson_cc TEXT, lesson_li TEXT
);
CREATE TABLE IF NOT EXISTS rule_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, rule_id TEXT, game_id TEXT,
  kind TEXT, at INT, note TEXT
);
"""

def conn():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")    # 背景分析寫入時，App 仍可讀
    c.execute("PRAGMA busy_timeout=30000")
    return c

def init():
    c = conn(); c.executescript(SCHEMA)
    for col, typ in (("moves", "TEXT"), ("game_elo", "INT")):   # 後加欄位：逐手棋譜、本局估分
        try: c.execute(f"ALTER TABLE games ADD COLUMN {col} {typ}")
        except sqlite3.OperationalError: pass
    c.commit(); c.close()

def upsert_game(c, g):
    c.execute("""INSERT INTO games(id,source,played_at,color,result,my_elo,opp,opp_elo,eco,url,pgn)
        VALUES(:id,:source,:played_at,:color,:result,:my_elo,:opp,:opp_elo,:eco,:url,:pgn)
        ON CONFLICT(id) DO UPDATE SET my_elo=excluded.my_elo, result=excluded.result,
            opp=excluded.opp, opp_elo=excluded.opp_elo, eco=excluded.eco, url=excluded.url""", g)

def save_analysis(c, gid, a):
    c.execute("UPDATE games SET accuracy=?, avg_cpl=?, quality=?, moves=?, game_elo=?, analyzed=1 WHERE id=?",
              (a["accuracy"], a["avg_cpl"], json.dumps(a["quality"]),
               json.dumps(a.get("line", [])), a.get("game_elo", 0), gid))
    c.execute("DELETE FROM mistakes WHERE game_id=?", (gid,))
    for m in a["mistakes"]:
        c.execute("""INSERT INTO mistakes(game_id,movenum,cat,category,loss,before_ev,after_ev,actual,best,fen)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (gid, m["movenum"], m["cat"], m["category"], m["loss"],
             m["before"], m["after"], m["actual"], m["best"], m["fen"]))
