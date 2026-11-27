package rocks.aston.hongguotv;

import java.util.HashMap;
import java.util.Map;

public final class MarsSmoothMotionControllerTest {
    private static int checks;
    private static final double ACTUAL_HZ = 60.000004;
    private static void check(boolean value, String message) {
        checks++; if (!value) throw new AssertionError(message);
    }
    private static void has(String json, String fragment) {
        check(json.contains(fragment), "Expected " + fragment + " in " + json);
    }
    private static void restored(MPVLib p, Map<String, String> before) {
        check(before.equals(p.values), "All original playback settings must be restored: " + p.values);
    }
    public static void main(String[] args) {
        String result;
        MPVLib noRate = new MPVLib();
        has(MarsSmoothMotionController.apply(noRate, true), "\"state\":\"unavailable\"");
        check(noRate.writes.isEmpty(), "No display rate must refuse enable without a fixed fallback");
        MPVLib p = new MPVLib();
        has(MarsSmoothMotionController.apply(p, false), "\"state\":\"off\"");
        check(p.writes.isEmpty(), "Default OFF must perform no writes");
        result = MarsSmoothMotionController.apply(null, false);
        has(result, "\"state\":\"unavailable\"");
        check(!result.contains("restore_failed"), "No player is not a restoration failure");
        for (double invalid : new double[] {0, -1, Double.NaN, Double.POSITIVE_INFINITY, 1000.001}) {
            MPVLib unknown = new MPVLib();
            has(MarsSmoothMotionController.apply(unknown, true, invalid), "\"state\":\"unavailable\"");
            check(unknown.writes.isEmpty(), "Invalid actual display rate must not write options");
        }
        Map<String, String> original = new HashMap<String, String>(p.values);
        result = MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(result, "\"state\":\"configured\""); has(result, "\"configured\":true");
        has(result, "\"display_sync_active\":null"); has(result, "\"interpolated_frames\":null");
        has(result, "\"display_fps\":null");
        check("display-resample".equals(p.values.get("video-sync")), "Display resample");
        check("yes".equals(p.values.get("interpolation")), "Interpolation requested");
        check("oversample".equals(p.values.get("tscale")), "Oversample requested");
        check("60.000004".equals(p.values.get("override-display-fps")), "Use measured Android refresh exactly, never fixed 60");
        has(result, "\"override_display_fps\":60.000004");
        check(p.writes.size() == 4, "Only four smoothing properties may change");
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        MarsSmoothMotionController.apply(p, false); restored(p, original);
        int count = p.writes.size(); MarsSmoothMotionController.apply(p, false);
        check(count == p.writes.size(), "Repeated OFF must not write");
        p = new MPVLib(); p.values.put("video-sync", "desync");
        p.values.put("interpolation", "yes"); p.values.put("tscale", "linear");
        original = new HashMap<String, String>(p.values);
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ); MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(MarsSmoothMotionController.apply(p, false), "\"state\":\"off\""); restored(p, original);
        p = new MPVLib(); original = new HashMap<String, String>(p.values);
        p.failKey = "interpolation"; p.failValue = "yes";
        result = MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(result, "\"state\":\"unavailable\""); restored(p, original);
        check(!result.contains("restore_failed"), "Successful rollback is not a restoration failure");
        p.failKey = null;
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        p.failKey = "video-sync"; p.failValue = "audio";
        result = MarsSmoothMotionController.apply(p, false);
        has(result, "\"state\":\"unavailable\"");
        has(result, "\"error\":\"restore_failed\"");
        p.failKey = null;
        has(MarsSmoothMotionController.apply(p, false), "\"state\":\"off\""); restored(p, original);
        p = new MPVLib(); original = new HashMap<String, String>(p.values);
        p.ignoredKey = "interpolation";
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"configured\":false"); restored(p, original);
        p = new MPVLib(); p.values.remove("tscale");
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"state\":\"unavailable\"");
        check(p.writes.isEmpty(), "Incomplete original snapshot must not mutate player");
        p = new MPVLib(); p.failMetrics = true;
        result = MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(result, "\"state\":\"configured\""); has(result, "\"display_fps\":null");
        p.failMetrics = false; p.values.put("display-sync-active", "false");
        p.values.put("interpolated-vo-frames", "0"); p.values.put("estimated-display-fps", "59.94");
        result = MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(result, "\"display_sync_active\":false"); has(result, "\"interpolated_frames\":0");
        has(result, "\"display_fps\":59.94");
        p.values.put("estimated-display-fps", "NaN");
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"display_fps\":null");
        p = new MPVLib(); original = new HashMap<String, String>(p.values);
        p.ignoredKey = "interpolation"; p.failKey = "video-sync"; p.failValue = "audio";
        result = MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(result, "\"state\":\"unavailable\"");
        has(result, "\"error\":\"restore_failed\"");
        check("display-resample".equals(p.values.get("video-sync")), "Rollback failure remains visible");
        p.failKey = null; p.ignoredKey = null;
        result = MarsSmoothMotionController.apply(p, false);
        has(result, "\"state\":\"off\""); restored(p, original);
        check(!result.contains("restore_failed"), "Verified restoration clears failure code");
        p = new MPVLib(); p.failReadKey = "tscale";
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"state\":\"unavailable\"");
        check(p.writes.isEmpty(), "Snapshot read failure must not write anything");
        p = new MPVLib(); p.nativeUnavailable = true;
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"state\":\"unavailable\"");
        check(p.writes.isEmpty(), "JNI linkage failure must not mutate player");
        p = new MPVLib(); original = new HashMap<String, String>(p.values);
        MPVLib second = new MPVLib(); second.values.put("video-sync", "vdrop");
        Map<String, String> secondOriginal = new HashMap<String, String>(second.values);
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ); MarsSmoothMotionController.apply(second, true, ACTUAL_HZ);
        p.values.put("video-sync", "audio"); // A later enable must repair drift, retaining originals.
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"configured\":true");
        MarsSmoothMotionController.apply(second, false); restored(second, secondOriginal);
        check("display-resample".equals(p.values.get("video-sync")), "Independent player snapshot");
        MarsSmoothMotionController.apply(p, false); restored(p, original);
        p = new MPVLib(); p.values.put("override-display-fps", "60.0002");
        original = new HashMap<String, String>(p.values);
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        check(p.writes.contains("override-display-fps=60.000004"), "First enable must submit actual measured rate even if close to original");
        int rateWrites = p.writes.size();
        has(MarsSmoothMotionController.apply(p, true, 0), "\"state\":\"unavailable\"");
        check(p.writes.size() == rateWrites, "Invalid subsequent rate must not guess or overwrite live options");
        MarsSmoothMotionController.apply(p, false, 0); restored(p, original);
        check(p.writes.contains("override-display-fps=60.0002"), "Disable must submit exact original literal even if numerically close");
        p = new MPVLib(); p.values.put("override-display-fps", "47.123456");
        original = new HashMap<String, String>(p.values);
        MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        has(MarsSmoothMotionController.apply(p, true, 59.94006), "\"state\":\"configured\"");
        check("59.94006".equals(p.values.get("override-display-fps")), "Updated actual display mode must replace requested override");
        has(MarsSmoothMotionController.apply(p, false, Double.NaN), "\"state\":\"off\""); restored(p, original);
        check(p.writes.contains("override-display-fps=47.123456"), "Restore exact original rate literal after repeated enable");
        p = new MPVLib(); p.canonicalOverride = true;
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"state\":\"configured\"");
        check("60.0".equals(p.values.get("override-display-fps")), "Canonical numeric readback may differ from requested literal");
        p.canonicalOverride = false; MarsSmoothMotionController.apply(p, false, 0);
        check("0".equals(p.values.get("override-display-fps")), "Canonical enable preserves original snapshot");
        p = new MPVLib(); p.ignoredKey = "override-display-fps";
        original = new HashMap<String, String>(p.values);
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"configured\":false"); restored(p, original);
        p = new MPVLib(); p.values.remove("override-display-fps");
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"state\":\"unavailable\"");
        check(p.writes.isEmpty(), "Absent refresh override original must not write");
        p = new MPVLib(); original = new HashMap<String, String>(p.values);
        p.failKey = "override-display-fps"; p.failValue = "60.000004";
        has(MarsSmoothMotionController.apply(p, true, ACTUAL_HZ), "\"configured\":false"); restored(p, original);
        p.failKey = null; MarsSmoothMotionController.apply(p, true, ACTUAL_HZ);
        p.failKey = "override-display-fps"; p.failValue = "0";
        has(MarsSmoothMotionController.apply(p, false, 0), "\"error\":\"restore_failed\"");
        p.failKey = null;
        has(MarsSmoothMotionController.apply(p, false, 0), "\"state\":\"off\""); restored(p, original);
        p = new MPVLib(); p.values.put("video-sync", "\"\\\n\t\u0001\ud800");
        System.out.println("JSON:" + MarsSmoothMotionController.apply(p, false));
        System.out.println("PASS: " + checks + " assertions (fake JNI boundary; no live interpolation claim)");
    }
}
