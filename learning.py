"""不二過學習迴路：偵測重複錯誤、提醒上次解法、靠真實對局判定畢業。"""
import time

# 錯誤類別 → 預設規則 + chess.com / Lichess 對應練習
CATALOG = {
    "G殘局": dict(title="贏棋要會收：殘局簡化、王走安全、別亂送",
        solution=">+3 先簡化換子；將軍前先問『這將軍有用嗎』",
        cc="https://www.chess.com/practice/endgames", li="https://lichess.org/practice"),
    "B戰術": dict(title="鋪路打技巧：先看對手有沒有送子、有沒有雙攻牽制",
        solution="對手一動先掃『他露了什麼』；走子前找將軍/吃子/威脅",
        cc="https://www.chess.com/puzzles", li="https://lichess.org/training"),
    "C王安全": dict(title="王安全：及時入堡、別讓 f7/f2 破口",
        solution="開局兩輕子出來就入堡；隨時注意己方王的弱格",
        cc="https://www.chess.com/lessons", li="https://lichess.org/practice"),
    "D開局": dict(title="開局原則：搶中心、發展輕子、別重複動子",
        solution="前 8 手以發展為主，同一子別動第三次，別太早走 f6",
        cc="https://www.chess.com/lessons", li="https://lichess.org/practice"),
    "E中局計畫": dict(title="中局計畫：改善最差子、找對方弱點、開線",
        solution="每步問『我最差的子是哪個、怎麼改善』",
        cc="https://www.chess.com/lessons", li="https://lichess.org/study"),
    "A掛子": dict(title="子要保護：別把子白送",
        solution="走子前最後一眼：我這步把哪個子變成沒保護？對手能白吃嗎？",
        cc="https://www.chess.com/puzzles", li="https://lichess.org/training"),
    "F交換判斷": dict(title="交換判斷：別用好子換爛子、別丟回優勢",
        solution="換子前問：誰換得更好？我換掉的是不是我最活躍的子？",
        cc="https://www.chess.com/lessons", li="https://lichess.org/practice"),
    "H時間管理": dict(title="時間管理：別在讀秒亂走",
        solution="開局熟招快走、留時間給中殘局關鍵局面；讀秒先走安全步",
        cc="https://www.chess.com/lessons", li="https://lichess.org/practice"),
}
ORDER = ["G殘局","B戰術","C王安全","D開局","E中局計畫","A掛子","F交換判斷","H時間管理"]  # 嚴重度排序（殘局收尾最痛）

def _now(): return int(time.time())

def _rule_id(cat): return "R-" + cat

def process_game(c, gid, mistakes):
    """一盤分析完就呼叫：建立/累犯規則，並對沒再犯的開放規則計算畢業。"""
    cats_hit = {}
    for m in mistakes:
        if m["cat"] in ("Mistake","Blunder"):           # 只有失誤/大失誤才進學習迴路
            cats_hit.setdefault(m["category"], m)        # 留該類最嚴重的一筆

    open_rules = {r["id"]: r for r in c.execute(
        "SELECT * FROM rules WHERE status!='✅已掌握'").fetchall()}

    # 1) 命中的類別：建新規則 or 記累犯（打回未掌握、清零）
    for cat, m in cats_hit.items():
        rid = _rule_id(cat); meta = CATALOG.get(cat, CATALOG["E中局計畫"])
        row = c.execute("SELECT * FROM rules WHERE id=?", (rid,)).fetchone()
        if not row:
            c.execute("""INSERT INTO rules(id,title,category,solution,status,created_at,clean_streak,times_seen,last_game,lesson_cc,lesson_li)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, meta["title"], cat, meta["solution"], "🔴未掌握", _now(), 0, 1, gid, meta["cc"], meta["li"]))
            c.execute("INSERT INTO rule_events(rule_id,game_id,kind,at,note) VALUES(?,?,?,?,?)",
                (rid, gid, "appeared", _now(), f"第{m['movenum']}手 {m['actual']} (損{m['loss']}cp)"))
        else:
            kind = "recurred" if row["status"] in ("🟡鞏固中","🔴未掌握") else "appeared"
            c.execute("""UPDATE rules SET status='🔴未掌握', clean_streak=0,
                times_seen=times_seen+1, last_game=? WHERE id=?""", (gid, rid))
            c.execute("INSERT INTO rule_events(rule_id,game_id,kind,at,note) VALUES(?,?,?,?,?)",
                (rid, gid, kind, _now(), f"第{m['movenum']}手 {m['actual']} 又犯（損{m['loss']}cp）"))

    # 2) 沒被命中的開放規則：這盤算「乾淨一盤」，往畢業推進
    for rid, r in open_rules.items():
        if r["category"] in cats_hit: continue
        if r["status"] == "🔴未掌握": continue            # 還沒按「我懂了」承諾前，不累積
        streak = r["clean_streak"] + 1
        status = "✅已掌握" if streak >= 3 else "🟡鞏固中"
        c.execute("UPDATE rules SET clean_streak=?, status=? WHERE id=?", (streak, status, rid))
        c.execute("INSERT INTO rule_events(rule_id,game_id,kind,at,note) VALUES(?,?,?,?,?)",
            (rid, gid, "avoided", _now(), f"乾淨一盤（{streak}/3）"))

def acknowledge(c, rid):
    """按『我懂了』＝承諾。從未掌握→鞏固中，開始計算連續乾淨盤。"""
    c.execute("UPDATE rules SET status='🟡鞏固中', clean_streak=0 WHERE id=? AND status='🔴未掌握'", (rid,))
    c.execute("INSERT INTO rule_events(rule_id,game_id,kind,at,note) VALUES(?,?,?,?,?)",
        (rid, "", "acknowledged", _now(), "我懂了，下次注意"))
