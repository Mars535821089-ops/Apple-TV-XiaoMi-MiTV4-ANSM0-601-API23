package main

import (
	"bytes"
	"context"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

func TestPreparedDimensionsRealTVHeader(t *testing.T) {
	path := os.Getenv("HONGGUO_DIMENSION_HEADER_FIXTURE")
	if path == "" {
		t.Skip("opt-in captured television container metadata")
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	w, h, ok := marsMP4VideoDimensions(bytes.NewReader(data), int64(len(data)))
	if !ok || w != 1280 || h != 720 {
		t.Fatalf("real header = %dx%d (%v), want independently probed 1280x720", w, h, ok)
	}
}

func TestPreparedDimensionsUnknownMetadataDoesNotBreakPlayback(t *testing.T) {
	for _, data := range [][]byte{nil, []byte("not mp4"), {0, 0, 0, 1, 'm', 'o', 'o', 'v'}, {0, 0, 0, 4, 'm', 'o', 'o', 'v'}} {
		job := &miniReelMediaJob{VideoWidth: 1920, VideoHeight: 1080, Quality: "1080P", Range: &miniReelRangeSource{Prefix: data}}
		marsApplyMediaDimensions(job)
		if job.Err != nil || job.VideoWidth != 1920 || job.VideoHeight != 1080 || job.Quality != "1080P" {
			t.Fatalf("unknown metadata damaged working playback: %+v", job)
		}
	}
}

func marsDimensionBox(kind string, payload []byte) []byte {
	box := make([]byte, 8+len(payload))
	binary.BigEndian.PutUint32(box, uint32(len(box)))
	copy(box[4:8], kind)
	copy(box[8:], payload)
	return box
}

func marsDimensionFixture() []byte {
	visual := make([]byte, 78)
	binary.BigEndian.PutUint16(visual[24:26], 1280)
	binary.BigEndian.PutUint16(visual[26:28], 720)
	stsd := make([]byte, 8)
	binary.BigEndian.PutUint32(stsd[4:8], 1)
	box := marsDimensionBox("stsd", append(stsd, marsDimensionBox("hvc1", visual)...))
	for _, kind := range []string{"stbl", "minf", "mdia", "trak", "moov"} {
		box = marsDimensionBox(kind, box)
	}
	return append(marsDimensionBox("ftyp", []byte("isom0000")), box...)
}

func TestPreparedDimensionsUseMediaAcrossProviders(t *testing.T) {
	for _, provider := range []string{"repair", "profile"} {
		for _, mode := range []string{"full", "range"} {
			t.Run(provider+"/"+mode, func(t *testing.T) {
				job := &miniReelMediaJob{Mode: mode, CodecMode: "default", ContentType: "1004"}
				resolve := func(context.Context, string, string, string) ([]miniReelOption, error) {
					return []miniReelOption{{URL: "https://media.example/fixture.mp4", Quality: "1080P", Width: 1280, Height: 1080, Codec: "bytevc1"}}, nil
				}
				sources := miniReelPlaybackSources{}
				if provider == "repair" {
					sources.repair = resolve
				} else {
					sources.profile = resolve
				}
				prepareMiniReelWithSources(context.Background(), job, "123", "456", "1080P", false, sources, func(miniReelOption) error {
					if mode == "range" {
						job.Range = &miniReelRangeSource{Prefix: marsDimensionFixture()}
						return nil
					}
					job.Path = filepath.Join(t.TempDir(), "fixture.mp4")
					return os.WriteFile(job.Path, marsDimensionFixture(), 0600)
				})
				if job.Err != nil || job.VideoWidth != 1280 || job.VideoHeight != 720 || job.Quality != "1080P" || job.VideoCodec != "bytevc1" {
					t.Fatalf("media dimensions or source choice not retained: %dx%d %q / %v", job.VideoWidth, job.VideoHeight, job.Quality, job.Err)
				}
			})
		}
	}
}
