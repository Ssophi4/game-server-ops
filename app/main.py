"""
Game Server Ops - API de servidor de juego simulado.

Simula un microservicio de un MMORPG que registra jugadores conectados
y su Poder de Combate (CP), usando Redis como almacenamiento en memoria
(el mismo patrón que usaría un servidor real para leaderboards de baja latencia).
"""
import os
import random
import time
import uuid

import redis
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
from pydantic import BaseModel

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

app = FastAPI(title="Game Server Ops", version="1.0.0")
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

# --- Métricas Prometheus ---
REQUEST_COUNT = Counter("game_requests_total", "Total de requests", ["endpoint"])
REQUEST_LATENCY = Histogram("game_request_latency_seconds", "Latencia por endpoint", ["endpoint"])
PLAYERS_CONNECTED = Counter("game_players_connected_total", "Jugadores conectados históricos")


class Player(BaseModel):
    name: str
    combat_power: int | None = None


@app.get("/health")
def health():
    """Usado por Kubernetes para liveness/readiness probes."""
    try:
        r.ping()
        return {"status": "ok", "redis": "connected"}
    except redis.ConnectionError:
        raise HTTPException(status_code=503, detail="redis unreachable")


@app.get("/metrics")
def metrics():
    """Endpoint scrapeado por Prometheus."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/players/connect")
def connect_player(player: Player):
    """Simula la conexión de un jugador y le asigna/guarda su CP."""
    start = time.time()
    player_id = str(uuid.uuid4())[:8]
    cp = player.combat_power or random.randint(1000, 999999)

    r.hset(f"player:{player_id}", mapping={"name": player.name, "cp": cp, "connected_at": time.time()})
    r.zadd("leaderboard:cp", {player_id: cp})

    REQUEST_COUNT.labels(endpoint="/players/connect").inc()
    PLAYERS_CONNECTED.inc()
    REQUEST_LATENCY.labels(endpoint="/players/connect").observe(time.time() - start)

    return {"player_id": player_id, "name": player.name, "combat_power": cp}


@app.get("/players/leaderboard")
def leaderboard(top: int = 10):
    """Top N jugadores por Poder de Combate (usa un sorted set de Redis)."""
    start = time.time()
    top_ids = r.zrevrange("leaderboard:cp", 0, top - 1, withscores=True)
    result = []
    for player_id, cp in top_ids:
        data = r.hgetall(f"player:{player_id}")
        result.append({"player_id": player_id, "name": data.get("name"), "combat_power": int(cp)})

    REQUEST_COUNT.labels(endpoint="/players/leaderboard").inc()
    REQUEST_LATENCY.labels(endpoint="/players/leaderboard").observe(time.time() - start)
    return {"top_players": result}


@app.get("/players/count")
def players_count():
    """Cantidad de jugadores actualmente 'conectados' (simulado)."""
    count = r.zcard("leaderboard:cp")
    REQUEST_COUNT.labels(endpoint="/players/count").inc()
    return {"connected_players": count}


@app.post("/simulate/load")
def simulate_load(n: int = 50):
    """Genera N jugadores simulados de una vez (prueba de carga simple)."""
    names = ["Oliver", "Evan", "Roland", "Esther", "Higgledy", "Kaltoro", "Lumie", "Toshi"]
    created = []
    for _ in range(n):
        cp = random.randint(1000, 999999)
        pid = str(uuid.uuid4())[:8]
        name = f"{random.choice(names)}_{random.randint(1,999)}"
        r.hset(f"player:{pid}", mapping={"name": name, "cp": cp, "connected_at": time.time()})
        r.zadd("leaderboard:cp", {pid: cp})
        created.append(pid)
    PLAYERS_CONNECTED.inc(n)
    return {"created": len(created)}
