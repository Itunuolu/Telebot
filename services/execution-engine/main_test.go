package main

import (
	"context"
	"testing"
	"time"

	"signalflow/execution-engine/risk"
)

func BenchmarkFullHotPathWithMockExecution(b *testing.B) {
	engine := newEngine()
	settings := risk.DefaultSettings("bench-user")
	settings.CopyingEnabled = true
	engine.cache.set("bench-user", settings)

	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		request := SignalRequest{
			UserID:            "bench-user",
			SourceID:          "bench-source",
			TelegramChatID:    "bench-chat",
			TelegramMessageID: time.Now().String(),
			RawText:           "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP1: 2360\nTP2: 2370",
			ReceivedAt:        time.Now().Format(time.RFC3339Nano),
		}
		response := engine.process(context.Background(), request)
		if !response.Accepted {
			b.Fatalf("expected accepted response, got %s", response.Status)
		}
	}
}

