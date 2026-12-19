import sys
import types

import pytest
from fastapi.testclient import TestClient

try:
    import tools
except Exception:
    tools = None

needs_data = pytest.mark.skipif(tools is None, reason="data files not available")


# ---------- fee engine (needs the data files) ----------

@needs_data
def test_fee_formula():
    assert tools.fee(10, 20, 100) == pytest.approx(10.2)


@needs_data
def test_empty_rule_list_applies_to_all():
    assert tools.fits([], "visa")


@needs_data
def test_rule_list_matches_only_listed_values():
    assert tools.fits(["visa"], "visa")
    assert not tools.fits(["visa"], "mastercard")


@needs_data
def test_shop_info_known_shop():
    assert tools.shop_info("Rafa_AI")["account_type"] == "D"


@needs_data
def test_shop_info_unknown_shop_returns_none():
    assert tools.shop_info("No_Such_Shop") is None


@needs_data
def test_fraud_rate_unknown_shop_returns_none():
    assert tools.fraud_rate_for("No_Such_Shop", 1, 365) is None


# ---------- API (the AI call is faked, so no key and no internet) ----------

@pytest.fixture
def client(monkeypatch):
    fake_agent = types.ModuleType("agent")
    fake_agent.ask = lambda question: "42"
    monkeypatch.setitem(sys.modules, "agent", fake_agent)
    monkeypatch.delitem(sys.modules, "app", raising=False)
    import app
    yield TestClient(app.app)
    sys.modules.pop("app", None)


def test_home_says_running(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "PayLens is running"}


def test_ask_returns_the_answer(client):
    response = client.post("/ask", json={"question": "How many shops?"})
    assert response.status_code == 200
    assert response.json() == {"question": "How many shops?", "answer": "42"}


def test_ask_without_question_is_rejected(client):
    response = client.post("/ask", json={})
    assert response.status_code == 422


def test_ask_with_wrong_type_is_rejected(client):
    response = client.post("/ask", json={"question": 123})
    assert response.status_code == 422
