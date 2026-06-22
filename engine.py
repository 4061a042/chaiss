"""本機 Stockfish 分析：吃 PGN → 回精確度 / 失誤 / 棋步品質。"""
import io, math, shutil, os
import chess, chess.pgn, chess.engine

def _find_stockfish():
    for p in (os.environ.get("STOCKFISH_PATH"), shutil.which("stockfish"),
              "/usr/games/stockfish", "/usr/local/bin/stockfish", "/opt/homebrew/bin/stockfish"):
        if p and os.path.exists(p): return p
    return "stockfish"
STOCKFISH = _find_stockfish()

def _clamp(cp): return max(-1500, min(1500, cp))

def _winperc(cp_white, color):
    cp = cp_white if color == chess.WHITE else -cp_white
    return 50 + 50*(2/(1+math.exp(-0.00368208*cp)) - 1)

def _move_acc(before, after):
    a = 103.1668*math.exp(-0.04354*max(0.0, before-after)) - 3.1669
    return max(0.0, min(100.0, a))

def _classify(loss):
    if loss >= 300: return "Blunder"
    if loss >= 150: return "Mistake"
    if loss >= 80:  return "Inaccuracy"
    return None

# 失誤類別 → 我們的 A–H 錯誤分類（粗略：用手數階段 + 類型推估，之後可精修）
def _phase_category(board, loss):
    pieces = chess.popcount(board.occupied)
    if pieces <= 8:  return "G殘局"
    if board.fullmove_number <= 8: return "D開局"
    return "B戰術" if loss >= 150 else "E中局計畫"

def analyze_pgn(pgn_text, me="hsepherd", depth=13):
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if not game: raise ValueError("PGN 解析失敗")
    h = game.headers
    white, black = h.get("White","?"), h.get("Black","?")
    me_white = white.lower() == me.lower()
    my_color = chess.WHITE if me_white else chess.BLACK

    engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH)
    try:
        engine.configure({"Threads": 2, "Hash": 128})
        limit = chess.engine.Limit(depth=depth)
        board = game.board()
        rec = []
        for mv in game.mainline_moves():
            info = engine.analyse(board, limit)
            rec.append(dict(turn=board.turn, fen=board.fen(),
                eval_before=info["score"].white().score(mate_score=100000),
                best_san=board.san(info["pv"][0]), actual_san=board.san(mv),
                movenum=board.fullmove_number))
            board.push(mv)
        final_eval = engine.analyse(board, limit)["score"].white().score(mate_score=100000)
    finally:
        engine.quit()

    quality = {"Best":0,"Good":0,"Inaccuracy":0,"Mistake":0,"Blunder":0}
    acc, mistakes, my_moves, my_loss = [], [], 0, 0
    for i, r in enumerate(rec):
        eb = _clamp(r["eval_before"])
        ea = _clamp(rec[i+1]["eval_before"] if i+1 < len(rec) else final_eval)
        loss = max(0, (eb-ea) if r["turn"]==chess.WHITE else (ea-eb))
        if r["turn"] != my_color: continue
        my_moves += 1; my_loss += loss
        acc.append(_move_acc(_winperc(eb,my_color), _winperc(ea,my_color)))
        if   loss>=300: quality["Blunder"]+=1
        elif loss>=150: quality["Mistake"]+=1
        elif loss>=80:  quality["Inaccuracy"]+=1
        elif loss>=20:  quality["Good"]+=1
        else:           quality["Best"]+=1
        cat = _classify(loss)
        if cat:
            mb = eb if r["turn"]==chess.WHITE else -eb
            ma = ea if r["turn"]==chess.WHITE else -ea
            b = chess.Board(r["fen"])
            mistakes.append(dict(movenum=r["movenum"], cat=cat,
                category=_phase_category(b, loss), loss=loss,
                before=round(mb/100,2), after=round(ma/100,2),
                actual=r["actual_san"], best=r["best_san"], fen=r["fen"]))
    return dict(white=white, black=black, result=h.get("Result"),
        my_color=("白" if me_white else "黑"), termination=h.get("Termination",""),
        accuracy=round(sum(acc)/len(acc),1) if acc else 0.0,
        avg_cpl=round(my_loss/my_moves) if my_moves else 0,
        quality=quality, mistakes=mistakes)
