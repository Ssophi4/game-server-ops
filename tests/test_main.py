import sys
import os
import fakeredis
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import main as m

m.r = fakeredis.FakeStrictRedis(decode_responses=True)

from fastapi.testclient import TestClient

client = TestClient(m.app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_connect_player():
    resp = client.post("/players/connect", json={"name": "TestPlayer"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "TestPlayer"
    assert data["combat_power"] > 0


def test_connect_player_fixed_cp():
    resp = client.post("/players/connect", json={"name": "Boss", "combat_power": 999999})
    assert resp.json()["combat_power"] == 999999


def test_leaderboard_sorted_desc():
    m.r.flushall()
    client.post("/players/connect", json={"name": "Low", "combat_power": 100})
    client.post("/players/connect", json={"name": "High", "combat_power": 5000})
    top = client.get("/players/leaderboard", params={"top": 2}).json()["top_players"]
    assert top[0]["combat_power"] >= top[1]["combat_power"]


def test_simulate_load():
    m.r.flushall()
    resp = client.post("/simulate/load", params={"n": 15})
    assert resp.json()["created"] == 15
    assert client.get("/players/count").json()["connected_players"] == 15


def test_metrics_endpoint():
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert b"game_requests_total" in resp.content
