"""把所有對局用 Stockfish 全分析（由舊到新，重建學習迴路）。
用法： python3 analyze_all.py [depth]   預設 depth 12（為了 162 盤的速度）
會先清空舊分析與規則，重新乾淨建立。"""
import sys, db, engine, learning, sources

DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 12
USER = "hsepherd"

c = db.conn()
print("抓 chess.com + Lichess 對局…", flush=True)
allg = sources.fetch_chesscom(USER, months=1)
try: allg += sources.fetch_lichess(USER)
except Exception as e: print("lichess 抓取略過：", e, flush=True)
for g in allg: db.upsert_game(c, g)
c.commit()
print(f"  入庫 {len(allg)} 盤（含 Lichess）", flush=True)

print("清空舊分析，準備全量重算…", flush=True)
c.execute("DELETE FROM mistakes"); c.execute("DELETE FROM rules"); c.execute("DELETE FROM rule_events")
c.execute("UPDATE games SET analyzed=0, accuracy=NULL, avg_cpl=NULL, quality=NULL")
c.commit()

rows = c.execute("SELECT id,pgn FROM games WHERE pgn!='' ORDER BY played_at ASC").fetchall()
total = len(rows)
print(f"共 {total} 盤要分析（depth {DEPTH}）", flush=True)
done = fail = 0
for i, row in enumerate(rows, 1):
    try:
        a = engine.analyze_pgn(row["pgn"], me=USER, depth=DEPTH)
        db.save_analysis(c, row["id"], a)
        learning.process_game(c, row["id"], a["mistakes"])
        c.commit(); done += 1
        if i % 10 == 0 or i == total:
            print(f"  進度 {i}/{total}  最新精確度 {a['accuracy']}%", flush=True)
    except Exception as e:
        fail += 1; print(f"  [{i}] {row['id']} 失敗：{e}", flush=True)

print(f"\n✅ 全量分析完成：成功 {done}、失敗 {fail}", flush=True)
rules = c.execute("SELECT status,times_seen,title FROM rules ORDER BY times_seen DESC").fetchall()
print("最終學習規則（依出現次數）：", flush=True)
for r in rules: print(f"  {r['status']} ×{r['times_seen']}  {r['title']}", flush=True)
c.close()
