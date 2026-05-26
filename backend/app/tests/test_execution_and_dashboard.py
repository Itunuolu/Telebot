import asyncio
from decimal import Decimal

from app.execution.base import OrderRequest
from app.execution.mock_adapter import MockExecutionAdapter


def test_mock_adapter_returns_successful_mock_broker_order_id():
    result = asyncio.run(
        MockExecutionAdapter().place_order(
            OrderRequest(
                user_id=1,
                trading_account_id=1,
                signal_id=1,
                symbol="XAUUSD",
                side="BUY",
                entry_type="market",
                entry_price=None,
                stop_loss=2340,
                take_profits=[2360],
                lot_size=Decimal("0.01"),
                slippage_points=20,
                execution_mode="MOCK",
            )
        )
    )

    assert result.success
    assert result.broker_order_id.startswith("MOCK-")


def test_dashboard_summary_returns_metrics(authed_client):
    client, headers = authed_client
    client.put("/api/settings/risk", headers=headers, json={"copying_enabled": True})
    client.post(
        "/api/trading-account/mock",
        headers=headers,
        json={"name": "Mock", "account_ref": "mock", "balance": "10000", "currency": "USD", "status": "active"},
    )
    client.post(
        "/api/telegram/test-message",
        headers=headers,
        json={"text": "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP: 2360"},
    )

    summary = client.get("/api/dashboard/summary", headers=headers)

    assert summary.status_code == 200
    body = summary.json()
    assert body["total_signals"] == 1
    assert body["copied_trades"] == 1
    assert body["execution_mode"] == "MOCK"


def test_metrics_endpoint_exposes_core_counters(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "signalflow_signals_total" in response.text
    assert "signalflow_trades_failed_total" in response.text
