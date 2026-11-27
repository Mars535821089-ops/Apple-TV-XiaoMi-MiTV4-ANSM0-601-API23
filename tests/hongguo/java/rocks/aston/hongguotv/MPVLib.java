package rocks.aston.hongguotv;

import java.util.HashMap;
import java.util.ArrayList;
import java.util.Map;
import java.util.List;

/** Fake JNI boundary only: no Android/native library is loaded by these tests. */
final class MPVLib {
    public final Map<String, String> values = new HashMap<String, String>();
    public final List<String> writes = new ArrayList<String>();
    public String failKey;
    public String failValue;
    public String ignoredKey;
    public boolean failMetrics;
    public boolean canonicalOverride;
    public boolean nativeUnavailable;
    public String failReadKey;
    public MPVLib() {
        values.put("video-sync", "audio"); values.put("interpolation", "no");
        values.put("tscale", "mitchell"); values.put("speed", "1.25");
        values.put("volume", "43"); values.put("hwdec", "mediacodec-copy");
        values.put("audio-delay", "0.125");
        values.put("override-display-fps", "0");
    }
    String getPropertyString(String key) {
        if (nativeUnavailable) throw new UnsatisfiedLinkError("JNI unavailable");
        if (key.equals(failReadKey)) throw new IllegalStateException("read failed");
        return values.get(key);
    }
    void setPropertyString(String key, String value) {
        writes.add(key + "=" + value);
        if (key.equals(failKey) && value.equals(failValue)) throw new IllegalStateException("injected");
        if (!key.equals(ignoredKey)) {
            if (canonicalOverride && key.equals("override-display-fps"))
                value = Double.toString(Math.round(Double.parseDouble(value) * 1000.0) / 1000.0);
            values.put(key, value);
        }
    }
    Boolean getPropertyBoolean(String key) {
        if (failMetrics) throw new IllegalStateException("metric unavailable");
        String value = values.get(key); return value == null ? null : Boolean.valueOf(value);
    }
    Integer getPropertyInt(String key) {
        if (failMetrics) throw new IllegalStateException("metric unavailable");
        String value = values.get(key); return value == null ? null : Integer.valueOf(value);
    }
    Double getPropertyDouble(String key) {
        if (failMetrics) throw new IllegalStateException("metric unavailable");
        String value = values.get(key); return value == null ? null : Double.valueOf(value);
    }
}
