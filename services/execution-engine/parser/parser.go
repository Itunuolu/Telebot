package parser

import (
	"regexp"
	"strconv"
	"strings"
)

type ParsedSignal struct {
	Intent          string    `json:"intent"`
	Symbol          string    `json:"symbol,omitempty"`
	Side            string    `json:"side,omitempty"`
	EntryType       string    `json:"entry_type,omitempty"`
	EntryPrice      *float64  `json:"entry_price,omitempty"`
	StopLoss        *float64  `json:"stop_loss,omitempty"`
	TakeProfits     []float64 `json:"take_profits"`
	Confidence      float64   `json:"confidence"`
	RejectionReason string    `json:"rejection_reason,omitempty"`
	RawText         string    `json:"raw_text"`
}

var (
	spaceRe      = regexp.MustCompile(`\s+`)
	buyFirstRe   = regexp.MustCompile(`(?m)^\s*(BUY|SELL)\s+(XAUUSD|GOLD)\s*$`)
	nowRe        = regexp.MustCompile(`(?m)^\s*(BUY|SELL)\s+(XAUUSD|GOLD)\s+NOW\s*$`)
	symbolSideRe = regexp.MustCompile(`(?m)^\s*(XAUUSD|GOLD)\s+(BUY|SELL)\s+(\d+(?:\.\d+)?)\s*$`)
	entryRe      = regexp.MustCompile(`(?im)^\s*ENTRY\s*:?\s*(\d+(?:\.\d+)?)\s*$`)
	slRe         = regexp.MustCompile(`(?im)^\s*SL\s*:?\s*(\d+(?:\.\d+)?)\s*$`)
	tpRe         = regexp.MustCompile(`(?im)^\s*TP\d*\s*:?\s*(\d+(?:\.\d+)?)\s*$`)
)

func Normalize(raw string) string {
	clean := strings.ReplaceAll(raw, "\r\n", "\n")
	clean = strings.ReplaceAll(clean, "\r", "\n")
	lines := strings.Split(clean, "\n")
	for i, line := range lines {
		lines[i] = strings.TrimSpace(spaceRe.ReplaceAllString(line, " "))
	}
	return strings.TrimSpace(strings.Join(lines, "\n"))
}

func NormalizeForHash(raw string) string {
	return strings.ToUpper(spaceRe.ReplaceAllString(Normalize(raw), " "))
}

func Parse(raw string) ParsedSignal {
	text := Normalize(raw)
	upper := strings.ToUpper(text)

	var side, symbol string
	var entryType string
	var entryPrice *float64

	if match := nowRe.FindStringSubmatch(upper); len(match) == 3 {
		side = match[1]
		symbol = normalizeSymbol(match[2])
		entryType = "market"
	} else if match := symbolSideRe.FindStringSubmatch(upper); len(match) == 4 {
		symbol = normalizeSymbol(match[1])
		side = match[2]
		entryType = "limit"
		entryPrice = parsePtr(match[3])
	} else if match := buyFirstRe.FindStringSubmatch(upper); len(match) == 3 {
		side = match[1]
		symbol = normalizeSymbol(match[2])
		entryType = "limit"
		if entry := entryRe.FindStringSubmatch(upper); len(entry) == 2 {
			entryPrice = parsePtr(entry[1])
		}
	} else {
		return ParsedSignal{
			Intent:          "unknown",
			Confidence:      0.0,
			RejectionReason: "known_safe_pattern_not_matched",
			RawText:         raw,
		}
	}

	stopLoss := (*float64)(nil)
	if match := slRe.FindStringSubmatch(upper); len(match) == 2 {
		stopLoss = parsePtr(match[1])
	}

	takeProfits := make([]float64, 0, 4)
	for _, match := range tpRe.FindAllStringSubmatch(upper, -1) {
		if len(match) == 2 {
			takeProfits = append(takeProfits, parse(match[1]))
		}
	}

	confidence := 0.95
	if stopLoss == nil || len(takeProfits) == 0 || (entryType == "limit" && entryPrice == nil) {
		confidence = 0.7
	}

	return ParsedSignal{
		Intent:      "open_trade",
		Symbol:      symbol,
		Side:        side,
		EntryType:   entryType,
		EntryPrice:  entryPrice,
		StopLoss:    stopLoss,
		TakeProfits: takeProfits,
		Confidence:  confidence,
		RawText:     raw,
	}
}

func normalizeSymbol(symbol string) string {
	if symbol == "GOLD" {
		return "XAUUSD"
	}
	return symbol
}

func parsePtr(raw string) *float64 {
	value := parse(raw)
	return &value
}

func parse(raw string) float64 {
	value, _ := strconv.ParseFloat(raw, 64)
	return value
}

