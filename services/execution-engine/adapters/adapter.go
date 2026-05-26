package adapters

import (
	"context"
	"fmt"
	"sync/atomic"
)

type OrderRequest struct {
	UserID           string    `json:"user_id"`
	TradingAccountID string   `json:"trading_account_id"`
	SignalID         string   `json:"signal_id"`
	Symbol           string   `json:"symbol"`
	Side             string   `json:"side"`
	EntryType        string   `json:"entry_type"`
	EntryPrice       *float64 `json:"entry_price,omitempty"`
	StopLoss         float64  `json:"stop_loss"`
	TakeProfits      []float64 `json:"take_profits"`
	LotSize          float64  `json:"lot_size"`
	SlippagePoints   int      `json:"slippage_points"`
	ExecutionMode    string   `json:"execution_mode"`
}

type ExecutionResult struct {
	Success       bool                   `json:"success"`
	BrokerOrderID string                 `json:"broker_order_id,omitempty"`
	Status        string                 `json:"status"`
	Message       string                 `json:"message"`
	RawResponse   map[string]interface{} `json:"raw_response"`
}

type Adapter interface {
	PlaceOrder(ctx context.Context, request OrderRequest) ExecutionResult
}

type MockAdapter struct {
	counter atomic.Uint64
}

func NewMockAdapter() *MockAdapter {
	return &MockAdapter{}
}

func (a *MockAdapter) PlaceOrder(_ context.Context, request OrderRequest) ExecutionResult {
	if request.Symbol == "" || request.Side == "" || request.LotSize <= 0 {
		return ExecutionResult{
			Success: false,
			Status:  "rejected",
			Message: "Mock adapter rejected invalid order payload",
			RawResponse: map[string]interface{}{
				"adapter": "mock",
				"reason":  "invalid_payload",
			},
		}
	}
	id := a.counter.Add(1)
	status := "pending"
	if request.EntryType == "market" {
		status = "open"
	}
	brokerOrderID := fmt.Sprintf("MOCK-HOT-%012d", id)
	return ExecutionResult{
		Success:       true,
		BrokerOrderID: brokerOrderID,
		Status:        status,
		Message:       "Mock hot-path order accepted",
		RawResponse: map[string]interface{}{
			"adapter":         "mock",
			"broker_order_id": brokerOrderID,
			"status":          status,
		},
	}
}

