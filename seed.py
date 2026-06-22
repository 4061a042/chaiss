"""初始化資料庫：抓全部對局(metadata) + 分析最近 N 盤 + 跑學習迴路。
用法： python3 seed.py [N]   (預設分析最近 6 盤)"""
import sys, db, engine, sources, learning

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
USER = "hsepherd"

db.init()
c = db.conn()

print("抓 chess.com 對局…")
games = sources.fetch_chesscom(USER, months=1)
for g in games: db.upsert_game(c, g)
c.commit()
print(f"  入庫 {len(games)} 盤")

todo = c.execute("SELECT id,pgn FROM games WHERE analyzed=0 AND pgn!='' ORDER BY played_at DESC LIMIT ?", (N,)).fetchall()
todo = list(reversed(todo))   # 由舊到新處理，累犯偵測才符合時間順序
print(f"用 Stockfish 分析最近 {len(todo)} 盤…")
for i, row in enumerate(todo, 1):
    try:
        a = engine.analyze_pgn(row["pgn"], me=USER)
        db.save_analysis(c, row["id"], a)
        learning.process_game(c, row["id"], a["mistakes"])
        c.commit()
        print(f"  [{i}/{len(todo)}] {row['id']} 精確度 {a['accuracy']}% 失誤 {len(a['mistakes'])}")
    except Exception as e:
        print(f"  [{i}] {row['id']} 失敗：{e}")

rules = c.execute("SELECT id,status,times_seen,title FROM rules ORDER BY times_seen DESC").fetchall()
print("\n產生的學習規則：")
for r in rules: print(f"  {r['status']} ×{r['times_seen']}  {r['title']}")
c.close()
print("\n✅ seed 完成")
