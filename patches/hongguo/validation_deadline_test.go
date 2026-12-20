package jsupdate

import (
	"bytes"
	"context"
	"errors"
	"testing"
	"time"
)

// A local synthetic loop tests cancellation propagation, not signing logic.
func TestValidationSelfTestPreservesDeadlineCause(t *testing.T) {
	l := newLab(t)
	cfg := l.config
	cfg.Dir = t.TempDir()
	old := []byte("selfTest:function(){return 4}")
	if bytes.Count(cfg.Embedded, old) != 1 {
		t.Fatal("test fixture self-test contract changed")
	}
	cfg.Embedded = bytes.Replace(cfg.Embedded, old, []byte("selfTest:function(){while(true){}}"), 1)
	cfg.ValidateTimeout = 200 * time.Millisecond
	manager, err := New(context.Background(), cfg)
	if manager != nil {
		manager.Close(context.Background())
		t.Fatal("nonterminating self-test was accepted")
	}
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("deadline cause lost: %v", err)
	}
}
