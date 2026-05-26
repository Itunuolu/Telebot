def test_duplicate_message_does_not_execute_twice(authed_client):
    client, headers = authed_client
    client.put("/api/settings/risk", headers=headers, json={"copying_enabled": True})
    client.post(
        "/api/trading-account/mock",
        headers=headers,
        json={"name": "Mock", "account_ref": "mock", "balance": "10000", "currency": "USD", "status": "active"},
    )
    source = client.get("/api/telegram/source", headers=headers).json()
    update = {
        "update_id": 100,
        "channel_post": {
            "message_id": 777,
            "chat": {"id": "-1001", "title": "Signals"},
            "date": 1700000000,
            "text": "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP: 2360",
        },
    }

    first = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=update)
    second = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=update)
    trades = client.get("/api/trades", headers=headers).json()
    signals = client.get("/api/signals", headers=headers).json()

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(trades) == 1
    assert any(signal["rejection_reason"] == "duplicate_signal" for signal in signals)


def test_repeated_signal_text_from_same_chat_does_not_execute_twice(authed_client):
    client, headers = authed_client
    client.put("/api/settings/risk", headers=headers, json={"copying_enabled": True})
    client.post(
        "/api/trading-account/mock",
        headers=headers,
        json={"name": "Mock", "account_ref": "mock", "balance": "10000", "currency": "USD", "status": "active"},
    )
    source = client.get("/api/telegram/source", headers=headers).json()
    first_update = {
        "update_id": 101,
        "channel_post": {
            "message_id": 778,
            "chat": {"id": "-1001", "title": "Signals"},
            "date": 1700000000,
            "text": "SELL GOLD NOW\nSL 2380\nTP 2350",
        },
    }
    repeated_text_update = {
        "update_id": 102,
        "channel_post": {
            "message_id": 779,
            "chat": {"id": "-1001", "title": "Signals"},
            "date": 1700000001,
            "text": "SELL GOLD NOW\nSL 2380\nTP 2350",
        },
    }

    first = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=first_update)
    second = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=repeated_text_update)
    trades = client.get("/api/trades", headers=headers).json()
    signals = client.get("/api/signals", headers=headers).json()

    assert first.status_code == 200
    assert second.status_code == 200
    assert len(trades) == 1
    duplicate = next(signal for signal in signals if signal["telegram_message_id"] == "779")
    assert duplicate["status"] == "rejected"
    assert duplicate["rejection_reason"] == "duplicate_signal"
