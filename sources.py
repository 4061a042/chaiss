"""對局來源：chess.com + Lichess 公開 API。用 curl 避開 macOS Python SSL 問題。"""
import json, subprocess, datetime

UA = "chess-coach/1.0 (contact: orange@expressingsuccess.com)"

def _curl(url, ndjson=False):
    headers = ["-H", f"User-Agent: {UA}"]
    if ndjson: headers += ["-H", "Accept: application/x-ndjson"]
    r = subprocess.run(["curl","-fsS",*headers,url], capture_output=True, text=True, timeout=40)
    if r.returncode != 0: raise RuntimeError(f"curl {r.returncode}: {r.stderr.strip()}")
    return r.stdout

def _outcome(res):
    if res == "win": return "勝"
    if res in ("agreed","repetition","stalemate","insufficient","50move","timevsinsufficient","draw"): return "和"
    return "負"

def fetch_chesscom(user, months=1):
    archives = json.loads(_curl(f"https://api.chess.com/pub/player/{user}/games/archives"))["archives"]
    out = []
    for url in archives[-months:]:
        for g in json.loads(_curl(url)).get("games", []):
            mw = g["white"]["username"].lower() == user.lower()
            me, opp = (g["white"], g["black"]) if mw else (g["black"], g["white"])
            gid = "cc_" + g.get("url","").rstrip("/").split("/")[-1]
            out.append(dict(id=gid, source="chess.com", played_at=g.get("end_time",0),
                color="白" if mw else "黑", result=_outcome(me["result"]),
                my_elo=me.get("rating",0), opp=opp["username"], opp_elo=opp.get("rating",0),
                eco=(g.get("eco","").split("/")[-1].replace("-"," ")[:40] if g.get("eco") else "-"),
                url=g.get("url",""), pgn=g.get("pgn","")))
    return out

_AI_ELO = {1:800, 2:1100, 3:1500, 4:1800, 5:2000, 6:2300, 7:2700, 8:2900}

def _li_name(p):
    """Lichess 玩家名稱 + 分數；對手是 AI 時回傳『Lichess AI Lv?』與近似 Elo。"""
    u = (p.get("user", {}) or {}).get("name")
    if u: return u, p.get("rating", 0)
    ai = p.get("aiLevel")
    if ai is not None: return f"Lichess AI Lv{ai}", _AI_ELO.get(ai, 1500)
    return "?", p.get("rating", 0)

def fetch_lichess(user, maxn=30):
    """Lichess 公開對局（NDJSON）。沒有帳號/沒對局就回空。"""
    try:
        txt = _curl(f"https://lichess.org/api/games/user/{user}?max={maxn}&pgnInJson=true&opening=true", ndjson=True)
    except Exception:
        return []
    out = []
    for line in txt.splitlines():
        if not line.strip(): continue
        g = json.loads(line)
        players = g.get("players",{})
        mw = players.get("white",{}).get("user",{}).get("name","").lower() == user.lower()
        me, opp = (players.get("white",{}), players.get("black",{})) if mw else (players.get("black",{}), players.get("white",{}))
        my_name, my_elo = _li_name(me)
        opp_name, opp_elo = _li_name(opp)
        winner = g.get("winner")
        res = "和" if not winner else ("勝" if (winner=="white")==mw else "負")
        out.append(dict(id="li_"+g.get("id",""), source="lichess",
            played_at=int(g.get("createdAt",0)/1000),
            color="白" if mw else "黑", result=res, my_elo=my_elo,
            opp=opp_name, opp_elo=opp_elo,
            eco=(g.get("opening",{}) or {}).get("name","-")[:40],
            url=f"https://lichess.org/{g.get('id','')}", pgn=g.get("pgn","")))
    return out
