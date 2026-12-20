package main

import (
	"bytes"
	"encoding/binary"
	"io"
	"log"
	"os"
)

// Read only the moov metadata. The media payload is neither loaded nor changed.
func marsMP4VideoDimensions(r io.ReaderAt, length int64) (int, int, bool) {
	for offset := int64(0); offset+8 <= length; {
		var header [16]byte
		if _, err := r.ReadAt(header[:8], offset); err != nil {
			return 0, 0, false
		}
		size, headerSize := int64(binary.BigEndian.Uint32(header[:4])), int64(8)
		if size == 1 {
			if _, err := r.ReadAt(header[8:], offset+8); err != nil {
				return 0, 0, false
			}
			extended := binary.BigEndian.Uint64(header[8:])
			if extended > uint64(length-offset) {
				return 0, 0, false
			}
			size, headerSize = int64(extended), 16
		} else if size == 0 {
			size = length - offset
		}
		if size < headerSize || size > length-offset {
			return 0, 0, false
		}
		if string(header[4:8]) == "moov" {
			// Bound metadata allocations on the API23 television.
			if size-headerSize > 8<<20 {
				return 0, 0, false
			}
			data := make([]byte, int(size-headerSize))
			if _, err := r.ReadAt(data, offset+headerSize); err != nil {
				return 0, 0, false
			}
			tracks, err := parseMP4Boxes(data, 0, len(data))
			if err != nil {
				return 0, 0, false
			}
			for _, track := range tracks {
				if track.Type != "trak" {
					continue
				}
				stsd, ok := findMP4Path(data, track, "mdia", "minf", "stbl", "stsd")
				if !ok || stsd.Payload+8 > stsd.End {
					continue
				}
				entries, err := parseMP4Boxes(data, stsd.Payload+8, stsd.End)
				if err != nil || uint32(len(entries)) != binary.BigEndian.Uint32(data[stsd.Payload+4:stsd.Payload+8]) {
					continue
				}
				for _, entry := range entries {
					switch entry.Type {
					case "avc1", "avc3", "hvc1", "hev1", "av01", "vp09", "mp4v", "encv":
						if entry.Payload+28 > entry.End {
							continue
						}
						w := int(binary.BigEndian.Uint16(data[entry.Payload+24 : entry.Payload+26]))
						h := int(binary.BigEndian.Uint16(data[entry.Payload+26 : entry.Payload+28]))
						if w > 0 && h > 0 {
							return w, h, true
						}
					}
				}
			}
			return 0, 0, false
		}
		offset += size
	}
	return 0, 0, false
}

func marsApplyMediaDimensions(job *miniReelMediaJob) {
	var reader io.ReaderAt
	var size int64
	if job.Path != "" {
		file, err := os.Open(job.Path)
		if err != nil {
			log.Printf("MarsDimensions: cache open failed (%T)", err)
			return
		}
		defer file.Close()
		stat, err := file.Stat()
		if err != nil {
			log.Printf("MarsDimensions: cache stat failed (%T)", err)
			return
		}
		reader, size = file, stat.Size()
	} else if job.Range != nil && len(job.Range.Prefix) > 0 {
		reader, size = bytes.NewReader(job.Range.Prefix), int64(len(job.Range.Prefix))
	} else {
		return
	}
	w, h, ok := marsMP4VideoDimensions(reader, size)
	if !ok {
		log.Print("MarsDimensions: container dimensions unavailable; retaining resolver metadata")
		return
	}
	if job.VideoWidth != w || job.VideoHeight != h {
		log.Printf("MarsDimensions: resolver=%dx%d container=%dx%d", job.VideoWidth, job.VideoHeight, w, h)
	}
	job.VideoWidth, job.VideoHeight = w, h
}
