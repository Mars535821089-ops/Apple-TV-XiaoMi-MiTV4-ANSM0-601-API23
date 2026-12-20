package main

import (
	"context"
	"encoding/json"
	"errors"
	"testing"
)

func TestRepairFailureDiagnosticsRetainCauseAfterRecovery(t *testing.T) {
	s, runtime, _ := repairServiceForTest(t)
	s.factory = func(context.Context) (repairRuntime, error) {
		return nil, errors.New("script_load_failed")
	}
	if err := s.setEnabled(true); err != nil {
		t.Fatal(err)
	}
	check := func(stage, reason string) {
		t.Helper()
		state := waitRepair(t, s)
		data, err := json.Marshal(state)
		if err != nil {
			t.Fatal(err)
		}
		var fields map[string]any
		if err = json.Unmarshal(data, &fields); err != nil {
			t.Fatal(err)
		}
		if fields["last_failure_stage"] != stage || fields["last_failure_reason"] != reason || fields["last_failure_at"] == nil {
			t.Fatalf("failure cause missing or overwritten: %s", data)
		}
	}
	check("initialization", "script_load_failed")
	s.factory = func(context.Context) (repairRuntime, error) { return runtime, nil }
	runtime.check = func(context.Context) error { return errors.New("all_update_routes_failed") }
	s.check()
	check("update", "all_update_routes_failed")
	runtime.check = nil
	s.check()
	if state := waitRepair(t, s); state.Event != "up_to_date" {
		t.Fatal(state)
	}
	check("update", "all_update_routes_failed")
}
