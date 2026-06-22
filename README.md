# ♟️ CHAISS · 我的西洋棋復盤系統

> 自學西洋棋的學習紀錄系統。像 Notion 一樣，把每盤復盤、錯誤、訓練都系統化存著。
> **chess.com ID：hsepherd**　|　目標：從 unrated 系統化提升

---

## 📌 每天怎麼用（流程）

1. 下完棋，跟我說「**復盤今天輸的**」（或給對手名 / 對局 id）
2. 我自動：抓 PGN → **本機 Stockfish 標失誤+最佳步** → 照模板復盤
3. 我自動寫進：`error-log.md`(錯誤)、`patterns.md`(統計)、`rules-tracker.md`(學會了沒)、`progress.md`(曲線)
4. 你**完全不用截圖**了——引擎在你電腦上跑
5. 週末說「**月結**」→ 我統整最常犯哪類、下週只練什麼

> 問課程問題：開頭打 `【問問題】`，我白話回答並存進 `error-log.md` 概念筆記。

---

## 📊 現況（chess.com 自動同步）

- **本月對局：162 盤｜85 勝 63 負 14 和｜勝率 52%**（2026/06）
- **目前 Elo：588**
- **已復盤：2 盤**
- ⚠️ **要盯的問題**：過早走 f6（詳見 `patterns.md`）
- 🔥 **本週最優先**：學會「王+車殺單王」（詳見 `training.md`）
- 📋 **待復盤**：見 `games-index.md`（自動列出最近負局）

## 🔌 自動化工具（已接好）

```bash
cd ~/chess-coach
python3 tools/fetch_games.py           # 抓最新對局 → games-index.md
python3 tools/analyze.py <id或對手名>    # 🔥 本機 Stockfish 18 復盤，自動標失誤+最佳步
python3 tools/get_pgn.py <id或對手名>    # 抽單盤 PGN
python3 tools/progress.py              # 更新成長曲線 progress.md
```
- ✅ **本機 Stockfish 18**：我自己跑引擎，**不用再截圖 Game Review**
- ✅ chess.com API：自動抓對局、PGN、Elo、成長曲線

---

## 🗂️ 檔案地圖

| 檔案 | 是什麼 |
|---|---|
| [error-log.md](error-log.md) | **主日誌**，像交易紀錄，一行一筆 |
| [patterns.md](patterns.md) | 重複錯誤統計（真正卡分的東西） |
| [rules-tracker.md](rules-tracker.md) | 🎓 我給的建議你**學會了沒 / 一犯再犯** |
| [progress.md](progress.md) | 📈 Elo 成長曲線 |
| [games-index.md](games-index.md) | chess.com 自動抓的對局 + 待復盤清單 |
| [training.md](training.md) | 目前訓練任務清單 |
| [reviews/](reviews/) | 每盤的完整復盤 |
| [templates/](templates/) | 復盤模板 + 每次要貼什麼 |
| [tools/](tools/) | Stockfish 分析 + chess.com 抓取腳本 |

---

## 🎯 我的學習優先序（不要跳級）

1 不掛子 → 2 看懂對方威脅 → 3 基本戰術 → 4 開局原則(中心/發展/入堡)
→ 5 中局計畫 → 6 殘局基本功 → 7 之後才碰開局理論

---

## 🧠 教練守則（給 AI 的鐵則）

1. **盤面只看 FEN**，不從 PGN 重播去想像盤面（會數錯子）。
2. **引擎值不准編**，只引用我貼的 Game Review 數據；沒有就說沒有。
3. **先列盤面、找吃子/將軍/威脅，再講戰術**。不套模板。
4. **白話**，國中生聽得懂，不文鄒鄒。
5. 寧可少講，也不能講錯棋盤事實。
