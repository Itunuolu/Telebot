package main

import (
	"context"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"sync"
	"time"

	"signalflow/execution-engine/adapters"
	"signalflow/execution-engine/idempotency"
	"signalflow/execution-engine/metrics"
	"signalflow/execution-engine/parser"
	"signalflow/execution-engine/risk"
)

type SignalRequest struct {
	UserID            string `json:"user_id"`
	SourceID          string `json:"source_id"`
	TelegramChatID    string `json:"telegram_chat_id"`
	TelegramMessageID string `json:"telegram_message_id"`
	RawText           string `json:"raw_text"`
	ReceivedAt        string `json:"received_at"`
}

type HotPathResponse struct {
	Accepted          bool                         `json:"accepted"`
	Status            string                       `json:"status"`
	Reason            *string                      `json:"reason"`
	InternalLatencyMS float64                      `json:"internal_latency_ms"`
	ParsedSignal      parser.ParsedSignal          `json:"parsed_signal"`
	OrderRequest      *adapters.OrderRequest        `json:"order_request,omitempty"`
	ExecutionResult   *adapters.ExecutionResult     `json:"execution_result,omitempty"`
	Metrics           metrics.LatencyMetrics        `json:"metrics"`
}

type riskCache struct {
	mu       sync.RWMutex
	settings map[string]risk.Settings
}

func newRiskCache() *riskCache {
	return &riskCache{settings: make(map[string]risk.Settings)}
}

func (c *riskCache) get(userID string) (risk.Settings, bool) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	settings, ok := c.settings[userID]
	return settings, ok
}

func (c *riskCache) set(userID string, settings risk.Settings) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.settings[userID] = settings
}

type engine struct {
	cache       *riskCache
	idempotency *idempotency.Store
	adapter     adapters.Adapter
}

func newEngine() *engine {
	return &engine{
		cache:       newRiskCache(),
		idempotency: idempotency.NewStore(24 * time.Hour),
		adapter:     adapters.NewMockAdapter(),
	}
}

func main() {
	engine := newEngine()
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok", "mode": "mock"})
	})
	mux.HandleFunc("POST /hot-path/signal", engine.handleHotPathSignal)
	mux.HandleFunc("PUT /cache/risk/{user_id}", engine.handleRiskCacheUpdate)
	mux.HandleFunc("POST /cache/invalidate/{user_id}", engine.handleRiskCacheInvalidate)

	addr := env("EXECUTION_ENGINE_ADDR", ":8080")
	log.Printf("SignalFlow execution engine listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, mux))
}

func (e *engine) handleHotPathSignal(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method_not_allowed"})
		return
	}

	var request SignalRequest
	if err := json.NewDecoder(r.Body).Decode(&request); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid_json"})
		return
	}

	response := e.process(r.Context(), request)
	writeJSON(w, http.StatusOK, response)
}

func (e *engine) handleRiskCacheUpdate(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPut {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method_not_allowed"})
		return
	}
	userID := r.PathValue("user_id")
	var settings risk.Settings
	if err := json.NewDecoder(r.Body).Decode(&settings); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid_json"})
		return
	}
	if settings.UserID == "" {
		settings.UserID = userID
	}
	e.cache.set(userID, settings)
	writeJSON(w, http.StatusOK, map[string]string{"status": "cached"})
}

func (e *engine) handleRiskCacheInvalidate(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method_not_allowed"})
		return
	}
	userID := r.PathValue("user_id")
	e.cache.mu.Lock()
	delete(e.cache.settings, userID)
	e.cache.mu.Unlock()
	writeJSON(w, http.StatusOK, map[string]string{"status": "invalidated"})
}

func (e *engine) process(ctx context.Context, request SignalRequest) HotPathResponse {
	timeline := metrics.Timeline{WebhookReceivedAt: receivedAt(request.ReceivedAt)}
	if timeline.WebhookReceivedAt.IsZero() {
		timeline.WebhookReceivedAt = time.Now()
	}

	dupKey := idempotency.Key(request.UserID, request.TelegramChatID, request.TelegramMessageID, request.RawText)
	if e.idempotency.SeenOrSet(dupKey, time.Now()) {
		timeline.ExecutionResponseReceivedAt = time.Now()
		built := metrics.Build(timeline)
		reason := "duplicate_signal"
		return HotPathResponse{
			Accepted:          false,
			Status:            "duplicate",
			Reason:            &reason,
			InternalLatencyMS: built.TotalInternalLatencyMS,
			Metrics:           built,
		}
	}

	timeline.ParserStartedAt = time.Now()
	parsed := parser.Parse(request.RawText)
	timeline.ParserCompletedAt = time.Now()
	if parsed.Intent == "unknown" {
		timeline.ExecutionResponseReceivedAt = time.Now()
		built := metrics.Build(timeline)
		reason := parsed.RejectionReason
		return HotPathResponse{
			Accepted:          false,
			Status:            "manual_review",
			Reason:            &reason,
			InternalLatencyMS: built.TotalInternalLatencyMS,
			ParsedSignal:      parsed,
			Metrics:           built,
		}
	}

	settings, ok := e.cache.get(request.UserID)
	if !ok {
		timeline.ValidationStartedAt = time.Now()
		timeline.ValidationCompletedAt = time.Now()
		timeline.ExecutionResponseReceivedAt = time.Now()
		built := metrics.Build(timeline)
		reason := "risk_settings_cache_missing"
		return HotPathResponse{
			Accepted:          false,
			Status:            "rejected",
			Reason:            &reason,
			InternalLatencyMS: built.TotalInternalLatencyMS,
			ParsedSignal:      parsed,
			Metrics:           built,
		}
	}

	timeline.ValidationStartedAt = time.Now()
	validation := risk.Validate(parsed, settings)
	timeline.ValidationCompletedAt = time.Now()
	if !validation.Accepted {
		timeline.ExecutionResponseReceivedAt = time.Now()
		built := metrics.Build(timeline)
		reason := validation.Reason
		return HotPathResponse{
			Accepted:          false,
			Status:            "rejected",
			Reason:            &reason,
			InternalLatencyMS: built.TotalInternalLatencyMS,
			ParsedSignal:      parsed,
			Metrics:           built,
		}
	}
	if parsed.StopLoss == nil {
		timeline.ExecutionResponseReceivedAt = time.Now()
		built := metrics.Build(timeline)
		reason := "stop_loss_required_for_hot_path_order"
		return HotPathResponse{
			Accepted:          false,
			Status:            "rejected",
			Reason:            &reason,
			InternalLatencyMS: built.TotalInternalLatencyMS,
			ParsedSignal:      parsed,
			Metrics:           built,
		}
	}

	orderRequest := adapters.OrderRequest{
		UserID:           request.UserID,
		TradingAccountID: settings.TradingAccountID,
		SignalID:         request.TelegramMessageID,
		Symbol:           parsed.Symbol,
		Side:             parsed.Side,
		EntryType:        parsed.EntryType,
		EntryPrice:       parsed.EntryPrice,
		StopLoss:         *parsed.StopLoss,
		TakeProfits:      parsed.TakeProfits,
		LotSize:          settings.FixedLot,
		SlippagePoints:   settings.SlippagePoints,
		ExecutionMode:    "MOCK",
	}
	timeline.OrderRequestCreatedAt = time.Now()
	timeline.ExecutionAdapterCalledAt = time.Now()
	executionResult := e.adapter.PlaceOrder(ctx, orderRequest)
	timeline.ExecutionResponseReceivedAt = time.Now()

	built := metrics.Build(timeline)
	status := "executed"
	accepted := true
	if !executionResult.Success {
		status = executionResult.Status
		accepted = false
	}
	return HotPathResponse{
		Accepted:          accepted,
		Status:            status,
		Reason:            nil,
		InternalLatencyMS: built.TotalInternalLatencyMS,
		ParsedSignal:      parsed,
		OrderRequest:      &orderRequest,
		ExecutionResult:   &executionResult,
		Metrics:           built,
	}
}

func receivedAt(raw string) time.Time {
	if raw == "" {
		return time.Time{}
	}
	parsed, err := time.Parse(time.RFC3339Nano, raw)
	if err != nil {
		return time.Time{}
	}
	return parsed
}

func writeJSON(w http.ResponseWriter, status int, payload interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}

func env(key, fallback string) string {
	value := os.Getenv(key)
	if value == "" {
		return fallback
	}
	return value
}
