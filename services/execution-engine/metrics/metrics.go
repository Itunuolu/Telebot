package metrics

import "time"

type Timeline struct {
	WebhookReceivedAt          time.Time `json:"webhook_received_at"`
	ParserStartedAt           time.Time `json:"parser_started_at"`
	ParserCompletedAt         time.Time `json:"parser_completed_at"`
	ValidationStartedAt       time.Time `json:"validation_started_at"`
	ValidationCompletedAt     time.Time `json:"validation_completed_at"`
	OrderRequestCreatedAt     time.Time `json:"order_request_created_at"`
	ExecutionAdapterCalledAt  time.Time `json:"execution_adapter_called_at"`
	ExecutionResponseReceivedAt time.Time `json:"execution_response_received_at"`
}

type LatencyMetrics struct {
	WebhookReceivedAt            string  `json:"webhook_received_at"`
	ParserStartedAt             string  `json:"parser_started_at"`
	ParserCompletedAt           string  `json:"parser_completed_at"`
	ValidationStartedAt         string  `json:"validation_started_at"`
	ValidationCompletedAt       string  `json:"validation_completed_at"`
	OrderRequestCreatedAt       string  `json:"order_request_created_at"`
	ExecutionAdapterCalledAt    string  `json:"execution_adapter_called_at"`
	ExecutionResponseReceivedAt string  `json:"execution_response_received_at"`
	TotalInternalLatencyMS      float64 `json:"total_internal_latency_ms"`
	ParserLatencyMS             float64 `json:"parser_latency_ms"`
	ValidationLatencyMS         float64 `json:"validation_latency_ms"`
	ExecutionAdapterLatencyMS   float64 `json:"execution_adapter_latency_ms"`
}

func Build(t Timeline) LatencyMetrics {
	return LatencyMetrics{
		WebhookReceivedAt:            format(t.WebhookReceivedAt),
		ParserStartedAt:             format(t.ParserStartedAt),
		ParserCompletedAt:           format(t.ParserCompletedAt),
		ValidationStartedAt:         format(t.ValidationStartedAt),
		ValidationCompletedAt:       format(t.ValidationCompletedAt),
		OrderRequestCreatedAt:       format(t.OrderRequestCreatedAt),
		ExecutionAdapterCalledAt:    format(t.ExecutionAdapterCalledAt),
		ExecutionResponseReceivedAt: format(t.ExecutionResponseReceivedAt),
		TotalInternalLatencyMS:      millis(t.WebhookReceivedAt, t.ExecutionResponseReceivedAt),
		ParserLatencyMS:             millis(t.ParserStartedAt, t.ParserCompletedAt),
		ValidationLatencyMS:         millis(t.ValidationStartedAt, t.ValidationCompletedAt),
		ExecutionAdapterLatencyMS:   millis(t.ExecutionAdapterCalledAt, t.ExecutionResponseReceivedAt),
	}
}

func millis(start, end time.Time) float64 {
	if start.IsZero() || end.IsZero() {
		return 0
	}
	return float64(end.Sub(start).Nanoseconds()) / 1_000_000
}

func format(value time.Time) string {
	if value.IsZero() {
		return ""
	}
	return value.UTC().Format(time.RFC3339Nano)
}

