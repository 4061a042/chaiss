"""Lichess Board API：站內跟 AI / 真人對弈。
token 一律從環境變數 LICHESS_TOKEN 讀，絕不寫進程式或檔案。"""
import os, subprocess, json
import chess

def _token(): return os.environ.get("LICHESS_TOKEN", "")
def has_token(): return bool(_token())

def _curl(method, path, fields=None, max_time=20):
    if not _token(): raise RuntimeError("LICHESS_TOKEN 未設定")
    cmd = ["curl", "-sS", "-m", str(max_time), "-X", method,
           "-H", f"Authorization: Bearer {_token()}"]
    for k, v in (fields or {}).items():
        cmd += ["-d", f"{k}={v}"]
    cmd.append("https://lichess.org" + path)
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout, r.returncode

def challenge_ai(level=2, color="random"):
    """馬上跟 Lichess AI（等級 1–8）開一盤，回傳 game id。"""
    out, _ = _curl("POST", "/api/challenge/ai", {"level": level, "color": color})
    d = json.loads(out)
    return d.get("id") or d.get("game", {}).get("id")

def get_state(game_id):
    """只讀串流第一筆 gameFull 就立刻關閉（~0.2s），不死等 timeout。"""
    cmd = ["curl", "-sN", "-m", "6", "-H", f"Authorization: Bearer {_token()}",
           f"https://lichess.org/api/board/game/stream/{game_id}"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    full = None
    try:
        for line in p.stdout:               # 讀到第一筆非空行就 break
            line = line.strip()
            if line:
                full = json.loads(line); break
    except Exception:
        full = None
    finally:
        try: p.terminate()
        except Exception: pass
    if not full:
        b = chess.Board()
        return dict(fen=b.fen(), moves="", status="unknown", turn="white",
                    my_color="white", white="", black="", legal=[], last_move=None)
    initial = full.get("initialFen", "startpos")
    white = (full.get("white", {}) or {}).get("id", "")
    black = (full.get("black", {}) or {}).get("id", "")
    st = full.get("state", {}) or {}
    moves, status = st.get("moves", ""), st.get("status", "started")
    b = chess.Board() if initial in ("startpos", "") else chess.Board(initial)
    for u in moves.split():
        try: b.push_uci(u)
        except Exception: pass
    me = os.environ.get("LICHESS_USER", "").lower()
    my_color = "white" if white == me else ("black" if black == me else "white")
    legal = [m.uci() for m in b.legal_moves] if ((b.turn == chess.WHITE) == (my_color == "white")) else []
    return dict(fen=b.fen(), moves=moves, status=status,
                turn=("white" if b.turn else "black"), my_color=my_color,
                white=white, black=black, legal=legal,
                last_move=(moves.split()[-1] if moves else None))

def make_move(game_id, uci):
    out, rc = _curl("POST", f"/api/board/game/{game_id}/move/{uci}")
    ok = rc == 0
    try: ok = ok and json.loads(out).get("ok", True)
    except Exception: pass
    return ok

def resign(game_id):
    _curl("POST", f"/api/board/game/{game_id}/resign")

_seek_proc = None
def seek_human(minutes=10, inc=0, rated=False, color="random"):
    """跟 Lichess 真人配對。seek 需要保持連線才有效，所以用背景 curl 撐著。"""
    global _seek_proc
    cancel_seek()
    cmd = ["curl", "-sS", "-m", "150", "-X", "POST",
           "-H", f"Authorization: Bearer {_token()}",
           "-d", f"time={minutes}", "-d", f"increment={inc}",
           "-d", f"rated={'true' if rated else 'false'}",
           "-d", f"color={color}", "-d", "variant=standard",
           "https://lichess.org/api/board/seek"]
    _seek_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def cancel_seek():
    global _seek_proc
    try:
        if _seek_proc and _seek_proc.poll() is None: _seek_proc.terminate()
    except Exception: pass
    _seek_proc = None

def playing_ids():
    """目前所有進行中的對局 id（用來偵測配對成功 / 清理）。"""
    out, _ = _curl("GET", "/api/account/playing")
    return [g["gameId"] for g in json.loads(out).get("nowPlaying", [])]

def resign_all():
    n = 0
    for gid in playing_ids():
        try: resign(gid); n += 1
        except Exception: pass
    return n

def current_game():
    """有沒有正在進行的對局（重整頁面後接回）。"""
    out, _ = _curl("GET", "/api/account/playing")
    games = json.loads(out).get("nowPlaying", [])
    return games[0]["gameId"] if games else None
