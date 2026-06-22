"""週報 / 錯誤追蹤：純讀查詢，無副作用。時間軸權威來源 = games.played_at（UTC epoch）。"""
import datetime, learning

ALL_CODES = ["A","B","C","D","E","F","G","H"]
CODE_TO_CAT = {"A":"A掛子","B":"B戰術","C":"C王安全","D":"D開局",
               "E":"E中局計畫","F":"F交換判斷","G":"G殘局","H":"H時間管理"}

REASON_TEMPLATES = {
  "A":"子沒保護就送掉：第{mv}手 {actual} 把子白送（均損約{avg}cp）",
  "B":"沒掃對手破綻：該走 {best} 抓子，你走 {actual}（均損約{avg}cp）",
  "C":"王沒顧好：{actual} 讓王受攻（均損約{avg}cp）",
  "D":"開局沒按原則：第{mv}手 {actual}（多為重複動子/早走f6）",
  "E":"沒計畫亂走：{actual} 沒改善最差子，該走 {best}（均損約{avg}cp）",
  "F":"換子吃虧：{actual} 丟回優勢，該留 {best}（均損約{avg}cp）",
  "G":"{stage}亂送把贏棋走掉：該走 {best} 收，你走 {actual}（均損約{avg}cp）",
  "H":"時間壓力下亂走：{actual} 多在殘局/讀秒出錯（均損約{avg}cp）",
}

def week_bounds(week=0):
    now = datetime.datetime.now(datetime.timezone.utc)
    monday = (now - datetime.timedelta(days=now.weekday())).replace(hour=0,minute=0,second=0,microsecond=0)
    ws = monday + datetime.timedelta(weeks=week)
    we = ws + datetime.timedelta(weeks=1)
    epoch = lambda d: int(d.timestamp())
    label = f"{ws.strftime('%Y/%m/%d')}–{(we-datetime.timedelta(days=1)).strftime('%m/%d')}"
    return epoch(ws), epoch(we), label

def _reason(c, code, cat, ws, we):
    row = c.execute("""SELECT m.movenum mv, m.actual, m.best, AVG(m.loss) avg
      FROM mistakes m JOIN games g ON g.id=m.game_id
      WHERE m.category=? AND m.cat IN ('Mistake','Blunder')
        AND g.played_at>=? AND g.played_at<?
      GROUP BY m.category ORDER BY MAX(m.loss) DESC LIMIT 1""", (cat, ws, we)).fetchone()
    if not row: return None
    stage = "開局" if row["mv"] <= 12 else "中局" if row["mv"] <= 32 else "殘局"
    return REASON_TEMPLATES[code].format(mv=row["mv"], actual=row["actual"],
        best=row["best"], avg=round(row["avg"] or 0), stage=stage)

def _performance(c, ws, we, pws, pwe):
    # 分平台：每個平台的本局表現分 vs 該平台自己的帳號分（不跨平台混 my_elo）
    rows = c.execute("""SELECT source, AVG(game_elo) pe, AVG(my_elo) ae, AVG(accuracy) acc,
      SUM(result='勝') w, SUM(result='負') l, SUM(result='和') d, COUNT(*) n
      FROM games WHERE analyzed=1 AND game_elo>0 AND played_at>=? AND played_at<?
      GROUP BY source ORDER BY n DESC""", (ws, we)).fetchall()
    plats = []
    for r in rows:
        pe = round(r["pe"] or 0); ae = round(r["ae"] or 0)
        plats.append(dict(source=r["source"], perf_elo=pe, account_elo=ae, diff=pe-ae,
            accuracy=round(r["acc"] or 0, 1), w=r["w"] or 0, l=r["l"] or 0, d=r["d"] or 0, games=r["n"] or 0))
    # 整體：game_elo 是絕對棋力估值，跨平台可平均（rating 才不能混）
    a = c.execute("""SELECT AVG(game_elo) pe, AVG(accuracy) acc, COUNT(*) n,
      SUM(result='勝') w, SUM(result='負') l, SUM(result='和') d
      FROM games WHERE analyzed=1 AND game_elo>0 AND played_at>=? AND played_at<?""", (ws, we)).fetchone()
    p = c.execute("SELECT AVG(game_elo) pe FROM games WHERE analyzed=1 AND game_elo>0 AND played_at>=? AND played_at<?", (pws, pwe)).fetchone()
    pe = round(a["pe"] or 0); ppe = round(p["pe"] or 0)
    dom = plats[0] if plats else None
    verdict = (f"{dom['source']}：你打出 {dom['perf_elo']}，{'高於' if dom['diff'] >= 0 else '低於'}帳號 {dom['account_elo']} {abs(dom['diff'])} 分"
               if dom else "本週沒有已分析對局")
    return dict(week_perf_elo=pe, week_accuracy=round(a["acc"] or 0, 1),
                prev_week_perf_elo=ppe, perf_trend=("+%d" % (pe-ppe) if pe >= ppe else str(pe-ppe)),
                week_record=dict(w=a["w"] or 0, l=a["l"] or 0, d=a["d"] or 0, games=a["n"] or 0),
                platforms=plats, verdict=verdict)

def _graduated(c, ws, we):
    return [dict(code=r["category"][0], category=r["category"], rule_id=r["id"], graduated_at=ws)
            for r in c.execute("""SELECT * FROM rules WHERE status='✅已掌握'
              AND id IN (SELECT rule_id FROM rule_events WHERE kind='avoided' AND at>=? AND at<?)""", (ws, we)).fetchall()]

def _summary(cats, c, ws, we):
    worst = max(cats, key=lambda x: x["week_cp_lost"], default=None)
    imp = min((x for x in cats if x["delta_vs_prev_week"] < 0), key=lambda x: x["delta_vs_prev_week"], default=None)
    g = c.execute("""SELECT COUNT(*) n, SUM(analyzed) an FROM games WHERE played_at>=? AND played_at<?""", (ws, we)).fetchone()
    mt = c.execute("""SELECT SUM(m.cat IN ('Mistake','Blunder')) mis, SUM(m.cat='Blunder') bl, SUM(m.loss) cp
      FROM mistakes m JOIN games g ON g.id=m.game_id WHERE g.played_at>=? AND g.played_at<?""", (ws, we)).fetchone()
    return dict(games_played=g["n"] or 0, games_analyzed=g["an"] or 0,
      total_mistakes=mt["mis"] or 0, total_blunders=mt["bl"] or 0, week_cp_lost=mt["cp"] or 0,
      worst_category=worst["category"] if worst and worst["week_cp_lost"] else None,
      most_improved_category=imp["category"] if imp else None,
      headline=(f"本週主要漏分點：{worst['category']}（{worst['week_count']} 局 {worst['week_cp_lost']}cp）。"
                if worst and worst["week_cp_lost"] else "本週沒有大失誤 ✅"))

def build(c, week=0):
    ws, we, label = week_bounds(week)
    pws, pwe, _ = week_bounds(week-1)
    wk = {r["category"]: r for r in c.execute("""
      SELECT m.category, COUNT(*) n, SUM(m.loss) cp, COUNT(DISTINCT m.game_id) games
      FROM mistakes m JOIN games g ON g.id=m.game_id
      WHERE m.cat IN ('Mistake','Blunder') AND g.played_at>=? AND g.played_at<?
      GROUP BY m.category""", (ws, we)).fetchall()}
    pwk = {r["category"]: r["games"] for r in c.execute("""
      SELECT m.category, COUNT(DISTINCT m.game_id) games
      FROM mistakes m JOIN games g ON g.id=m.game_id
      WHERE m.cat IN ('Mistake','Blunder') AND g.played_at>=? AND g.played_at<?
      GROUP BY m.category""", (pws, pwe)).fetchall()}
    tot = {r["category"]: r for r in c.execute("""
      SELECT m.category, COUNT(DISTINCT m.game_id) total_games, COUNT(*) total_moves,
             SUM(m.loss) total_cp, AVG(m.loss) avg_cp, MAX(g.played_at) last_at
      FROM mistakes m JOIN games g ON g.id=m.game_id
      WHERE m.cat IN ('Mistake','Blunder') GROUP BY m.category""").fetchall()}
    rules = {r["category"]: r for r in c.execute("SELECT * FROM rules").fetchall()}
    cats = []
    for code in ALL_CODES:
        cat = CODE_TO_CAT[code]; w = wk.get(cat); t = tot.get(cat); r = rules.get(cat)
        cats.append(dict(
          code=code, category=cat, rule_id="R-"+cat,
          title=(r["title"] if r else learning.CATALOG.get(cat, {}).get("title", "")),
          status=(r["status"] if r else "—"),
          total_count=(t["total_games"] if t else 0),
          week_count=(w["games"] if w else 0),
          prev_week_count=pwk.get(cat, 0),
          delta_vs_prev_week=(w["games"] if w else 0) - pwk.get(cat, 0),
          total_cp_lost=(t["total_cp"] if t else 0),
          week_cp_lost=(w["cp"] if w else 0),
          avg_cp_lost=round(t["avg_cp"]) if t and t["avg_cp"] else 0,
          is_recurring=bool(t and t["total_games"] >= 2),
          top_reason=_reason(c, code, cat, ws, we),
          last_seen_at=(t["last_at"] if t else 0),
          clean_streak=(r["clean_streak"] if r else 0),
          graduation_progress=f"{(r['clean_streak'] if r else 0)}/3",
          advice=learning.CATALOG.get(cat, {}).get("solution", ""),
          train_cc=(r["lesson_cc"] if r else learning.CATALOG.get(cat, {}).get("cc", "")),
          train_li=(r["lesson_li"] if r else learning.CATALOG.get(cat, {}).get("li", "")),
        ))
    cats.sort(key=lambda x: (-x["week_cp_lost"], -x["total_count"]))
    return dict(week_start=ws, week_end=we, week_label=label, is_current_week=(week == 0),
                categories=cats, performance=_performance(c, ws, we, pws, pwe),
                summary=_summary(cats, c, ws, we),
                recurring=[x for x in cats if x["is_recurring"]],
                new_this_week=[x for x in cats if x["week_count"] > 0 and x["total_count"] <= x["week_count"]],
                graduated_this_week=_graduated(c, ws, we))
