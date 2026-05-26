package risk

import "signalflow/execution-engine/parser"

type Settings struct {
	UserID               string             `json:"user_id"`
	CopyingEnabled       bool               `json:"copying_enabled"`
	ExecutionMode        string             `json:"execution_mode"`
	RiskMode             string             `json:"risk_mode"`
	FixedLot             float64            `json:"fixed_lot"`
	RequireStopLoss      bool               `json:"require_stop_loss"`
	RequireTakeProfit    bool               `json:"require_take_profit"`
	MinConfidence        float64            `json:"min_confidence"`
	AllowedSymbols       map[string]bool    `json:"allowed_symbols"`
	SymbolMappings       map[string]string  `json:"symbol_mappings"`
	SlippagePoints       int                `json:"slippage_points"`
	AllowMarketExecution bool               `json:"allow_market_execution"`
	AllowPendingOrders   bool               `json:"allow_pending_orders"`
	TradingAccountID     string             `json:"trading_account_id"`
	Extra                map[string]float64 `json:"extra,omitempty"`
}

type ValidationResult struct {
	Accepted bool   `json:"accepted"`
	Reason   string `json:"reason,omitempty"`
}

func DefaultSettings(userID string) Settings {
	return Settings{
		UserID:               userID,
		CopyingEnabled:       false,
		ExecutionMode:        "MOCK",
		RiskMode:             "FIXED_LOT",
		FixedLot:             0.01,
		RequireStopLoss:      true,
		RequireTakeProfit:    true,
		MinConfidence:        0.75,
		AllowedSymbols:       map[string]bool{"XAUUSD": true, "EURUSD": true, "GBPUSD": true, "BTCUSD": true, "NAS100": true, "US30": true},
		SymbolMappings:       map[string]string{"GOLD": "XAUUSD", "NASDAQ": "NAS100", "DOW": "US30"},
		SlippagePoints:       20,
		AllowMarketExecution: true,
		AllowPendingOrders:   true,
		TradingAccountID:     "mock-primary",
	}
}

func Validate(parsed parser.ParsedSignal, settings Settings) ValidationResult {
	if !settings.CopyingEnabled {
		return ValidationResult{Accepted: false, Reason: "copying_disabled"}
	}
	if settings.ExecutionMode != "MOCK" {
		return ValidationResult{Accepted: false, Reason: "real_execution_disabled"}
	}
	if parsed.Intent != "open_trade" {
		return ValidationResult{Accepted: false, Reason: "unsupported_intent"}
	}
	if parsed.Side == "" {
		return ValidationResult{Accepted: false, Reason: "side_missing"}
	}
	if parsed.Symbol == "" {
		return ValidationResult{Accepted: false, Reason: "symbol_missing"}
	}
	if !settings.AllowedSymbols[parsed.Symbol] {
		return ValidationResult{Accepted: false, Reason: "symbol_not_allowed"}
	}
	if parsed.Confidence < settings.MinConfidence {
		return ValidationResult{Accepted: false, Reason: "confidence_below_minimum"}
	}
	if settings.RequireStopLoss && parsed.StopLoss == nil {
		return ValidationResult{Accepted: false, Reason: "stop_loss_required"}
	}
	if settings.RequireTakeProfit && len(parsed.TakeProfits) == 0 {
		return ValidationResult{Accepted: false, Reason: "take_profit_required"}
	}
	if parsed.EntryType == "market" && !settings.AllowMarketExecution {
		return ValidationResult{Accepted: false, Reason: "market_execution_disabled"}
	}
	if parsed.EntryType != "market" && !settings.AllowPendingOrders {
		return ValidationResult{Accepted: false, Reason: "pending_orders_disabled"}
	}
	if settings.RiskMode != "FIXED_LOT" {
		return ValidationResult{Accepted: false, Reason: "risk_mode_not_hot_path_supported"}
	}
	if settings.FixedLot <= 0 {
		return ValidationResult{Accepted: false, Reason: "fixed_lot_must_be_positive"}
	}
	return ValidationResult{Accepted: true}
}

