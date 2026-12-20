package main

import "testing"

func TestQualityDimensionsPreserveKnownPixels(t *testing.T) {
	for _, tc := range []struct{ name string; height, want int }{
		{"landscape", 720, 720}, {"portrait", 1920, 1920}, {"unknown", 0, 1080},
	} {
		t.Run(tc.name, func(t *testing.T) {
			options := miniReelOptionsFromModel(map[string]any{"video_list": []any{map[string]any{
				"main_url": "https://media.example/high.mp4", "codec_type": "h264",
				"vwidth": 1280, "vheight": tc.height, "quality_desc": "1080P",
			}}})
			if len(options) != 1 || options[0].Height != tc.want || options[0].Width != 1280 || options[0].Quality != "1080P" {
				t.Fatalf("options = %+v, want known dimensions and independent 1080P label", options)
			}
		})
	}
}

func TestQualityDimensionsKeepAdvertisedChoicesAndAutoPolicy(t *testing.T) {
	options := []miniReelOption{
		{URL: "https://media.example/high.mp4", Width: 1280, Height: 720, Quality: "1080P"},
		{URL: "https://media.example/medium.mp4", Width: 1280, Height: 720, Quality: "720P"},
	}
	qualities := miniReelQualities(options)
	if len(qualities) != 2 || qualities[0] != "720P" || qualities[1] != "1080P" {
		t.Fatalf("advertised choices lost: %v", qualities)
	}
	if selected, err := selectMiniReelQuality(options, "1080P", false); err != nil || selected.URL != options[0].URL {
		t.Fatalf("explicit choice changed: %+v / %v", selected, err)
	}
	if selected := chooseMiniReelOption(options); selected.URL != options[1].URL {
		t.Fatalf("existing AUTO 720P policy changed: %+v", selected)
	}
}
