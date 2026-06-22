"""實際下一整盤 vs Lichess AI（用本機 Stockfish 幫我選步），下到分出勝負。
透過 App 的 API 走子（token 在 App 端，本腳本不碰）。"""
import subprocess, json, time, sys
import chess, chess.engine

BASE = "http://127.0.0.1:8000"
def api(method, path):
    r = subprocess.run(["curl","-sS","-X",method,BASE+path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.stdout.strip() else {}

level = sys.argv[1] if len(sys.argv) > 1 else "1"
g = api("POST", f"/api/play/new?level={level}&color=white")
gid = g.get("id")
if not gid:
    print("開局失敗:", g); sys.exit(1)
print(f"✅ 開局 vs AI 等級{level}，gid={gid}", flush=True)

eng = chess.engine.SimpleEngine.popen_uci("/usr/local/bin/stockfish")
eng.configure({"Threads": 2})
moves = 0; last = ""
for _ in range(250):
    st = api("GET", f"/api/play/state/{gid}")
    status = st.get("status", "")
    if status not in ("started", "created"):
        last = status; break
    if st.get("turn") == st.get("my_color"):
        board = chess.Board(st["fen"])
        mv = eng.play(board, chess.engine.Limit(time=0.1)).move
        api("POST", f"/api/play/move/{gid}/{mv.uci()}")
        moves += 1
        if moves % 5 == 0: print(f"  已下 {moves} 手…", flush=True)
        time.sleep(0.25)
    else:
        time.sleep(0.4)
eng.quit()
print(f"🏁 對局結束：共 {moves} 手，結果狀態 = {last}", flush=True)
print(f"   gid={gid}（Lichess: https://lichess.org/{gid}）", flush=True)
