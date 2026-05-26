package idempotency

import (
	"strconv"
	"testing"
	"time"
)

func BenchmarkDuplicateCheck(b *testing.B) {
	store := NewStore(24 * time.Hour)
	raw := "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP1: 2360\nTP2: 2370"

	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		key := Key("bench-user", "bench-chat", strconv.Itoa(i), raw)
		if store.SeenOrSet(key, time.Now()) {
			b.Fatal("did not expect duplicate")
		}
	}
}
