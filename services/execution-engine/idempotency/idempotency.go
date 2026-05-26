package idempotency

import (
	"crypto/sha256"
	"encoding/hex"
	"sync"
	"time"

	"signalflow/execution-engine/parser"
)

type Store struct {
	mu      sync.Mutex
	ttl     time.Duration
	entries map[string]time.Time
}

func NewStore(ttl time.Duration) *Store {
	return &Store{ttl: ttl, entries: make(map[string]time.Time)}
}

func Key(userID, chatID, messageID, rawText string) string {
	digest := sha256.Sum256([]byte(parser.NormalizeForHash(rawText)))
	return userID + ":" + chatID + ":" + messageID + ":" + hex.EncodeToString(digest[:])
}

func (s *Store) SeenOrSet(key string, now time.Time) bool {
	s.mu.Lock()
	defer s.mu.Unlock()

	if expiresAt, ok := s.entries[key]; ok && expiresAt.After(now) {
		return true
	}
	s.entries[key] = now.Add(s.ttl)
	return false
}

func (s *Store) Cleanup(now time.Time) {
	s.mu.Lock()
	defer s.mu.Unlock()

	for key, expiresAt := range s.entries {
		if !expiresAt.After(now) {
			delete(s.entries, key)
		}
	}
}

