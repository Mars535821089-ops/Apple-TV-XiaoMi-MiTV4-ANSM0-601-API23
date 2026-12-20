package main

import (
	"context"
	"errors"
	"testing"
	"time"
)

func repairStartupCheck(t *testing.T, s *playbackRepairService) <-chan struct{} {
	t.Helper()
	check, ok := any(s.check).(func() <-chan struct{})
	if !ok {
		t.Fatal("startup cannot wait for local runtime initialization")
	}
	return check()
}

func awaitRepairStartup(t *testing.T, ready <-chan struct{}) {
	t.Helper()
	select {
	case <-ready:
	case <-time.After(2 * time.Second):
		t.Fatal("initialization did not release startup")
	}
}

func TestRepairStartupWaitsForLocalInitializationOnly(t *testing.T) {
	s, runtime, _ := repairServiceForTest(t)
	s.enabled = true
	initEntered, releaseInit := make(chan struct{}), make(chan struct{})
	checkEntered, releaseCheck := make(chan struct{}), make(chan struct{})
	s.factory = func(ctx context.Context) (repairRuntime, error) {
		close(initEntered)
		select {
		case <-releaseInit:
			return runtime, nil
		case <-ctx.Done():
			return nil, ctx.Err()
		}
	}
	runtime.check = func(ctx context.Context) error {
		close(checkEntered)
		select {
		case <-releaseCheck:
			return nil
		case <-ctx.Done():
			return ctx.Err()
		}
	}
	ready := repairStartupCheck(t, s)
	awaitRepairStartup(t, initEntered)
	select {
	case <-ready:
		t.Fatal("startup opened before initialization")
	default:
	}
	close(releaseInit)
	awaitRepairStartup(t, ready)
	awaitRepairStartup(t, checkEntered)
	if !s.status().Checking {
		t.Fatal("test did not retain the pending remote check")
	}
	close(releaseCheck)
	waitRepair(t, s)
}

func TestRepairStartupDisabledAndFailureDoNotHang(t *testing.T) {
	s, _, _ := repairServiceForTest(t)
	if ready := repairStartupCheck(t, s); ready != nil {
		t.Fatal("disabled repair must not delay startup")
	}
	s.enabled = true
	s.factory = func(context.Context) (repairRuntime, error) {
		return nil, errors.New("script_load_failed")
	}
	awaitRepairStartup(t, repairStartupCheck(t, s))
	if state := waitRepair(t, s); state.Event != "check_failed" {
		t.Fatal("initialization failure was hidden", state)
	}
}

func TestRepairStartupCancellationReleasesSignal(t *testing.T) {
	s, _, _ := repairServiceForTest(t)
	s.enabled = true
	entered := make(chan struct{})
	s.factory = func(ctx context.Context) (repairRuntime, error) {
		close(entered)
		<-ctx.Done()
		return nil, ctx.Err()
	}
	ready := repairStartupCheck(t, s)
	awaitRepairStartup(t, entered)
	if err := s.setEnabled(false); err != nil {
		t.Fatal(err)
	}
	awaitRepairStartup(t, ready)
	if state := s.status(); state.Enabled || state.Source != "native" {
		t.Fatal("canceled initialization changed the user choice", state)
	}
}
