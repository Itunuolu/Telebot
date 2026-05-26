package risk

import (
	"testing"

	"signalflow/execution-engine/parser"
)

func BenchmarkParserAndValidation(b *testing.B) {
	settings := DefaultSettings("bench-user")
	settings.CopyingEnabled = true
	raw := "SELL GOLD NOW\nSL 2380\nTP 2350"

	b.ReportAllocs()
	for i := 0; i < b.N; i++ {
		parsed := parser.Parse(raw)
		result := Validate(parsed, settings)
		if !result.Accepted {
			b.Fatalf("expected accepted validation, got %s", result.Reason)
		}
	}
}

