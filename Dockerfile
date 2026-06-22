# Zeabur 部署用：Python + Stockfish 一起打包
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends stockfish curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV STOCKFISH_PATH=/usr/games/stockfish
# Zeabur 會給 $PORT
CMD ["sh","-c","uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
