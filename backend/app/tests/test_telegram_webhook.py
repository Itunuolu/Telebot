def test_webhook_endpoint_stores_raw_update(authed_client):
    client, headers = authed_client
    source = client.get("/api/telegram/source", headers=headers).json()
    update = {
        "update_id": 101,
        "message": {
            "message_id": 44,
            "chat": {"id": "123", "title": "Test Chat"},
            "date": 1700000000,
            "text": "SELL GOLD NOW\nSL 2380\nTP 2350",
        },
    }

    response = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=update)
    signal_id = response.json()["signal_id"]
    signal = client.get(f"/api/signals/{signal_id}", headers=headers).json()

    assert response.status_code == 200
    assert signal["raw_update"]["update_id"] == 101
    assert signal["raw_text"].startswith("SELL GOLD")


def test_webhook_rejects_untrusted_chat_when_allowlist_locked(authed_client):
    client, headers = authed_client
    source = client.get("/api/telegram/source", headers=headers).json()
    client.put(
        "/api/telegram/source",
        headers=headers,
        json={"allowed_chat_ids": ["trusted-chat"], "allow_unknown_chats": False},
    )
    update = {
        "update_id": 102,
        "message": {
            "message_id": 45,
            "chat": {"id": "untrusted-chat", "title": "Unknown Chat"},
            "date": 1700000000,
            "text": "SELL GOLD NOW\nSL 2380\nTP 2350",
        },
    }

    response = client.post(f"/api/telegram/webhook/{source['source_secret']}", json=update)
    signal_id = response.json()["signal_id"]
    signal = client.get(f"/api/signals/{signal_id}", headers=headers).json()

    assert response.status_code == 200
    assert signal["status"] == "rejected"
    assert signal["rejection_reason"] == "telegram_chat_not_allowed"
