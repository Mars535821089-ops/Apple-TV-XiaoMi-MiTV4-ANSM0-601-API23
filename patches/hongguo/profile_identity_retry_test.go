package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"strings"
	"sync/atomic"
	"testing"

	"github.com/aston314/hongguo-tv/core/internal/playbackprofile"
	"github.com/aston314/hongguo-tv/core/internal/resolverwire"
)

func TestNativeProfileRefreshesIdentityAfterEmptyModel(t *testing.T) {
	loaded, err := loadNativeProfile(context.Background(), playbackprofile.Builtin(), playbackprofile.Version)
	if err != nil {
		t.Fatal(err)
	}
	r := loaded.(*nativeProfileRuntime)
	defer r.Close(context.Background())
	var registrations atomic.Int32
	r.identity = newMiniReelPlaybackDeviceCache(func() (miniReelDevice, error) {
		return miniReelRecoveryDevice(fmt.Sprint(registrations.Add(1))), nil
	})
	const vid = "7706514645208534041"
	var requests atomic.Int32
	r.client = &http.Client{Transport: miniReelTestRoundTripper(func(req *http.Request) (*http.Response, error) {
		requests.Add(1)
		deviceID := req.URL.Query().Get("device_id")
		if req.Method == http.MethodGet && req.URL.Query().Get("video_id") != vid {
			t.Errorf("GET lost video ID: %s", req.URL.Path)
		}
		if deviceID == "1" {
			return &http.Response{StatusCode: http.StatusOK, Header: http.Header{}, Body: io.NopCloser(strings.NewReader(""))}, nil
		}
		if req.Method != http.MethodGet {
			t.Errorf("refreshed request method = %s, want GET", req.Method)
		}
		model := codecFallbackModel("bytevc1", vid, 60)
		body, _ := json.Marshal(map[string]any{"code": 0, "data": map[string]any{"video_model_data": map[string]any{vid: map[string]any{"video_model": model}}}})
		return &http.Response{StatusCode: http.StatusOK, Header: http.Header{"Content-Type": []string{"application/json"}}, Body: io.NopCloser(bytes.NewReader(body))}, nil
	})}
	out, err := r.Resolve(context.Background(), resolverwire.Request{VID: vid, CodecMode: "default", ContentType: "1004"})
	if err != nil || len(out) != 1 || out[0].Codec != "bytevc1" {
		t.Fatalf("resolved options = %#v, error = %v", out, err)
	}
	if registrations.Load() != 2 || requests.Load() != 4 {
		t.Fatalf("registrations/requests = %d/%d, want 2/4", registrations.Load(), requests.Load())
	}
}
