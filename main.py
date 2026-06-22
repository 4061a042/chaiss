"""FastAPI：復盤系統後端。"""
import os, json
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

HERE = os.path.dirname(__file__)

def _load_env():
    """讀本機 app/.env（已 gitignore），把祕密（如 LICHESS_TOKEN）放進環境變數。"""
    p = os.path.join(HERE, ".env")
    if os.path.exists(p):
        for line in open(p):
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
_load_env()

import db, engine, sources, learning, play, weekly as weekly_report

USER_CC = os.environ.get("CHESSCOM_USER", "hsepherd")
USER_LI = os.environ.get("LICHESS_USER", "")   # 你的 lichess 帳號

app = FastAPI(title="Chess Coach")
db.init()

@app.on_event("startup")
def _boot():
    """部署後第一次啟動：若資料庫是空的，先抓對局 metadata（快，不跑引擎），UI 才不會空白。"""
    try:
        c = db.conn(); n = c.execute("SELECT COUNT(*) FROM games").fetchone()[0]; c.close()
        if n == 0:
            games = sources.fetch_chesscom(USER_CC, months=1)
            if USER_LI:
                try: games += sources.fetch_lichess(USER_LI)
                except Exception: pass
            c = db.conn()
            for g in games: db.upsert_game(c, g)
            c.commit(); c.close()
            print(f"[startup] 首次抓入 {len(games)} 盤 metadata（按『同步』可開始分析）")
    except Exception as e:
        print("[startup] 略過自動抓取：", e)

@app.get("/")
def home(): return FileResponse(os.path.join(HERE, "static", "index.html"))

@app.post("/api/sync")
def sync(limit: int = 3):
    """抓 chess.com(+lichess) → 新棋入庫 → 分析最新 limit 盤未分析的 → 跑學習迴路。"""
    c = db.conn(); added = 0
    games = sources.fetch_chesscom(USER_CC, months=1)
    if USER_LI: games += sources.fetch_lichess(USER_LI)
    for g in games:
        before = c.execute("SELECT 1 FROM games WHERE id=?", (g["id"],)).fetchone()
        db.upsert_game(c, g)
        if not before: added += 1
    c.commit()
    todo = c.execute("SELECT id,pgn FROM games WHERE analyzed=0 AND pgn!='' ORDER BY played_at DESC LIMIT ?",
                     (limit,)).fetchall()
    analyzed = 0
    for row in todo:
        try:
            a = engine.analyze_pgn(row["pgn"], me=USER_CC)
            db.save_analysis(c, row["id"], a)
            learning.process_game(c, row["id"], a["mistakes"]); c.commit(); analyzed += 1
        except Exception as e:
            print("analyze fail", row["id"], e)
    c.close()
    return {"added": added, "analyzed": analyzed}

@app.post("/api/reanalyze")
def reanalyze(limit: int = 8):
    """重跑最近 limit 盤的引擎分析（補上逐手棋譜/估分），不動學習迴路、不重複計次。"""
    c = db.conn()
    rows = c.execute("SELECT id,pgn FROM games WHERE pgn!='' ORDER BY played_at DESC LIMIT ?",
                     (limit,)).fetchall()
    done = 0
    for row in rows:
        try:
            a = engine.analyze_pgn(row["pgn"], me=USER_CC)
            db.save_analysis(c, row["id"], a); c.commit(); done += 1
        except Exception as e:
            print("reanalyze fail", row["id"], e)
    c.close()
    return {"reanalyzed": done}

@app.post("/api/rules/{rid}/ack")
def ack(rid: str):
    c = db.conn(); learning.acknowledge(c, rid); c.commit(); c.close()
    return {"ok": True}

@app.get("/api/overview")
def overview():
    c = db.conn()
    allg = c.execute("SELECT * FROM games ORDER BY played_at").fetchall()
    anals = [g for g in allg if g["analyzed"]]
    main_games = [g for g in allg if g["source"]=="chess.com"] or allg  # Elo/曲線只看 chess.com（Lichess 分制不同）
    # 成長曲線（每日收盤 Elo）
    byday = {}
    for g in main_games:
        import datetime
        d = datetime.datetime.utcfromtimestamp(g["played_at"]).strftime("%m/%d")
        byday[d] = g["my_elo"]
    curve = [{"day": k, "elo": v} for k, v in byday.items()]
    # 規則（弱點 + 畢業）
    rules = [dict(r) for r in c.execute("SELECT * FROM rules").fetchall()]
    rank = {"🔴未掌握":0, "🟡鞏固中":1, "✅已掌握":2}
    # 依「還沒掌握」優先、再依真實出現次數排（最常犯的排最前 = 今日最該補）
    rules.sort(key=lambda r: (rank.get(r["status"],9), -r["times_seen"]))
    for r in rules:
        r["events"] = [dict(e) for e in c.execute(
            "SELECT * FROM rule_events WHERE rule_id=? ORDER BY at DESC LIMIT 4", (r["id"],)).fetchall()]
    top = next((r for r in rules if r["status"] != "✅已掌握"), None)
    # 最近對局（已分析）
    recent = []
    for g in sorted(anals, key=lambda x: x["played_at"], reverse=True)[:8]:
        ms = [dict(m) for m in c.execute(
            """SELECT movenum, cat, category, loss, before_ev AS before, after_ev AS after,
               actual, best, fen FROM mistakes WHERE game_id=? ORDER BY loss DESC""", (g["id"],)).fetchall()]
        gg = dict(g); gg["quality"] = json.loads(g["quality"]) if g["quality"] else {}
        gg["mistakes"] = ms
        gg["moves"] = json.loads(g["moves"]) if g["moves"] else []
        gg["game_elo"] = g["game_elo"] or 0
        import datetime
        gg["day"] = datetime.datetime.utcfromtimestamp(g["played_at"]).strftime("%m/%d")
        recent.append(gg)
    # 強項統計
    accs = [g["accuracy"] for g in anals if g["accuracy"]]
    qsum = {"Best":0,"Good":0,"Inaccuracy":0,"Mistake":0,"Blunder":0}
    for g in anals:
        for k,v in (json.loads(g["quality"]) if g["quality"] else {}).items(): qsum[k]+=v
    tot = sum(qsum.values()) or 1
    clean = sum(1 for g in anals if (json.loads(g["quality"]) if g["quality"] else {}).get("Blunder",0)==0)
    strengths = {
        "avg_accuracy": round(sum(accs)/len(accs),1) if accs else 0,
        "best_share": round(qsum["Best"]*100/tot),
        "clean_games": clean, "analyzed": len(anals),
    }
    w = sum(1 for g in allg if g["result"]=="勝"); l = sum(1 for g in allg if g["result"]=="負"); dd = sum(1 for g in allg if g["result"]=="和")
    c.close()
    return JSONResponse(dict(
        stats=dict(total=len(allg), w=w, l=l, d=dd, elo=main_games[-1]["my_elo"] if main_games else 0,
                   peak=max([g["my_elo"] for g in main_games], default=0)),
        curve=curve, rules=rules, top=top, recent=recent, strengths=strengths))

@app.get("/api/games")
def games():
    c = db.conn()
    rows = [dict(g) for g in c.execute("SELECT id,source,played_at,color,result,my_elo,opp,opp_elo,eco,url,accuracy,analyzed FROM games ORDER BY played_at DESC").fetchall()]
    c.close(); return rows

@app.get("/api/weekly")
def weekly(week: int = 0):
    """錯誤追蹤週報（純讀）。week=0 本週、-1 上週。"""
    c = db.conn()
    try: return JSONResponse(weekly_report.build(c, week))
    finally: c.close()

@app.get("/api/bot/move")
def bot_move(fen: str, skill: int = 3):
    """站內對弈：Stockfish 回一步。"""
    try: return engine.best_move(fen, skill=skill)
    except Exception as e: return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/api/eval")
def api_eval(fen: str):
    """復盤探索：給 FEN 回引擎評估 + 主線（前端試走法用）。"""
    try: return engine.eval_fen(fen)
    except Exception as e: return JSONResponse({"error": str(e)}, status_code=500)

@app.get("/api/game/{gid}")
def game_detail(gid: str):
    """單局完整資料（逐手棋譜 + 失誤 + 品質）：給復盤紀錄歸檔展開用。"""
    c = db.conn()
    try:
        g = c.execute("SELECT * FROM games WHERE id=?", (gid,)).fetchone()
        if not g: return JSONResponse({"error": "not found"}, status_code=404)
        ms = [dict(m) for m in c.execute(
            """SELECT movenum, cat, category, loss, before_ev AS before, after_ev AS after,
               actual, best, fen FROM mistakes WHERE game_id=? ORDER BY loss DESC""", (gid,)).fetchall()]
        gg = dict(g)
        gg["quality"] = json.loads(g["quality"]) if g["quality"] else {}
        gg["mistakes"] = ms
        gg["moves"] = json.loads(g["moves"]) if g["moves"] else []
        gg["game_elo"] = g["game_elo"] or 0
        import datetime
        gg["day"] = datetime.datetime.utcfromtimestamp(g["played_at"]).strftime("%m/%d")
        return JSONResponse(gg)
    finally:
        c.close()

# ---- 站內對弈（Lichess Board API）----
@app.get("/play")
def play_page(): return FileResponse(os.path.join(HERE, "static", "play.html"))

@app.get("/api/play/status")
def play_status():
    gid = None
    if play.has_token():
        try: gid = play.current_game()
        except Exception: pass
    return {"enabled": play.has_token(), "current": gid}

@app.post("/api/play/new")
def play_new(level: int = 2, color: str = "random"):
    return {"id": play.challenge_ai(level, color)}

@app.get("/api/play/state/{gid}")
def play_state(gid: str):
    return play.get_state(gid)

@app.post("/api/play/move/{gid}/{uci}")
def play_move(gid: str, uci: str):
    return {"ok": play.make_move(gid, uci)}

@app.post("/api/play/resign/{gid}")
def play_resign(gid: str):
    play.resign(gid); return {"ok": True}

@app.post("/api/play/seek")
def play_seek(minutes: int = 10, inc: int = 0):
    play.seek_human(minutes, inc); return {"ok": True}

@app.post("/api/play/seek/cancel")
def play_seek_cancel():
    play.cancel_seek(); return {"ok": True}

@app.get("/api/play/games")
def play_games():
    try: return {"ids": play.playing_ids()}
    except Exception: return {"ids": []}

@app.post("/api/play/cleanup")
def play_cleanup():
    play.cancel_seek(); return {"resigned": play.resign_all()}

app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")
