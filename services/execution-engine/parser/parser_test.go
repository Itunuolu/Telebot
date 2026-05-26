package parser

import "testing"

var benchmarkSignal = "BUY XAUUSD\nEntry: 2350\nSL: 2340\nTP1: 2360\nTP2: 2370"

func TestParseHighConfidenceSignal(t *testing.T) {
	parsed := Parse(benchmarkSignal)
	if parsed.Intent != "open_trade" || parsed.Symbol != "XAUUSD" || parsed.Side != "BUY" {
		t.Fatalf("unexpected parse result: %+v", parsed)
	}
	if parsed.StopLoss == nil || len(parsed.TakeProfits) != 2 {
		t.Fatalf("expected SL and two TPs: %+v", parsed)
	}
}

func TestParseUnknownGoesManualReviewCandidate(t *testing.T) {
	parsed := Parse("Maybe gold up soon")
	if parsed.Intent != "unknown" || parsed.RejectionReason == "" {
		t.Fatalf("expected unknown parse: %+v", parsed)
	}
}

func BenchmarkParserOnly(b *testing.B) {
	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		parsed := Parse(benchmarkSignal)
		if parsed.Intent != "open_trade" {
			b.Fatal("unexpected parse failure")
		}
	}
}

