# 部署到 Zeabur

這個 App 已經是「容器化就緒」（`Dockerfile` 裡會自動裝 Stockfish）。

## 步驟

1. **把 `app/` 這個資料夾推到一個 GitHub repo**（只要 app 資料夾的內容）。
   ```bash
   cd ~/chess-coach/app
   git init && git add . && git commit -m "chess coach app"
   gh repo create chess-coach --private --source=. --push   # 或手動建 repo 再 push
   ```

2. **Zeabur → New Project → Deploy from GitHub** → 選這個 repo。
   Zeabur 會偵測到 `Dockerfile` 自動 build（Python + Stockfish）。

3. **設定環境變數**（Zeabur 專案 → Variables）：
   ```
   CHESSCOM_USER = hsepherd
   LICHESS_USER  = hsepherd
   DB_PATH       = /data/chesscoach.db
   ```

4. **資料持久化**（重要）：SQLite 預設存在容器內，重新部署會消失。
   在 Zeabur 為這個服務掛一個 **Volume**，掛載路徑 `/data`，
   搭配上面的 `DB_PATH=/data/chesscoach.db`，資料就不會掉。
   （未來資料量大可再換 Zeabur 的 Postgres。）

5. 部署完成後開網址：
   - 第一次啟動會自動抓你的對局清單（metadata）。
   - 按右上「**同步最新棋局**」就會開始用 Stockfish 分析。

## 本機跑（開發用）
```bash
cd ~/chess-coach/app
LICHESS_USER=hsepherd CHESSCOM_USER=hsepherd python3 -m uvicorn main:app --port 8000
python3 analyze_all.py 12   # 全量重算（含 Lichess）
```

## 備註
- chess.com 政策禁止 iframe 嵌入「對弈介面」，所以「在站內下棋」只支援 **Lichess**（embed + Board API）。
- chess.com 對局在站內以「關鍵失誤局面棋盤 + 回放連結」呈現。
