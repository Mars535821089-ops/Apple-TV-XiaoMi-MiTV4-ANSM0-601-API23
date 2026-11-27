package rocks.aston.hongguotv;

import java.util.WeakHashMap;

/**
 * Optional MPV frame blending; callers own the player's lifecycle/UI thread.
 * "configured" verifies options only, never proves that frames were blended.
 * No Android-24 collection/default-interface or other new library APIs are used.
 */
public final class MarsSmoothMotionController {
    private static final String[] KEYS = {"video-sync", "interpolation", "tscale", "override-display-fps"};
    // Values contain strings only, so the weak keys are not retained indirectly.
    private static final WeakHashMap<MPVLib, String[]> ORIGINALS =
            new WeakHashMap<MPVLib, String[]>();

    private MarsSmoothMotionController() { }

    /** Default is OFF at the caller; an untouched OFF request never writes. */
    public static String apply(MPVLib player, boolean enabled) {
        return apply(player, enabled, 0);
    }

    /** actualDisplayHz must come from the current Android Display, never a guessed rate. */
    public static synchronized String apply(MPVLib player, boolean enabled, double actualDisplayHz) {
        if (player == null) return status(null, "unavailable", false);
        String[] original = ORIGINALS.get(player);
        if (!enabled) {
            if (original == null) return status(player, "off", false);
            boolean restored = restore(player, original);
            if (restored) ORIGINALS.remove(player);
            return status(player, restored ? "off" : "unavailable", false,
                    restored ? "" : "restore_failed");
        }
        if (Double.isNaN(actualDisplayHz) || Double.isInfinite(actualDisplayHz)
                || actualDisplayHz <= 0 || actualDisplayHz > 1000)
            return status(player, "unavailable", false);
        String[] target = {"display-resample", "yes", "oversample", Double.toString(actualDisplayHz)};
        boolean firstEnable = original == null;
        try {
            if (original == null) {
                original = new String[KEYS.length];
                for (int i = 0; i < KEYS.length; i++) {
                    original[i] = player.getPropertyString(KEYS[i]);
                    // Without an exact original, enabling could not be reversed.
                    if (original[i] == null || original[i].length() == 0)
                        return status(player, "unavailable", false);
                }
                ORIGINALS.put(player, original);
            }
            for (int i = 0; i < KEYS.length; i++) {
                String actual = player.getPropertyString(KEYS[i]);
                // Submit the measured rate on first enable; subsequent readback
                // may use MPV's canonical numeric format without causing churn.
                if (!equivalent(i, target[i], actual)
                        || (firstEnable && i == 3 && !target[i].equals(actual)))
                    player.setPropertyString(KEYS[i], target[i]);
            }
            for (int i = 0; i < KEYS.length; i++) {
                if (!equivalent(i, target[i], player.getPropertyString(KEYS[i])))
                    throw new IllegalStateException("Smoothing option readback failed");
            }
            return status(player, "configured", true);
        } catch (RuntimeException e) {
            return failedEnable(player, original);
        } catch (LinkageError e) {
            return failedEnable(player, original);
        }
    }

    private static String failedEnable(MPVLib player, String[] original) {
        boolean restoreFailed = false;
        if (original != null && ORIGINALS.containsKey(player)) {
            if (restore(player, original)) ORIGINALS.remove(player);
            else restoreFailed = true;
        }
        return status(player, "unavailable", false, restoreFailed ? "restore_failed" : "");
    }

    private static boolean restore(MPVLib player, String[] original) {
        boolean success = true;
        // Try every setting even if one fails; retain the snapshot for a retry.
        for (int i = 0; i < KEYS.length; i++) {
            try {
                // Always submit the exact saved literal when it differs;
                // only verification allows numeric canonicalization.
                if (!original[i].equals(player.getPropertyString(KEYS[i])))
                    player.setPropertyString(KEYS[i], original[i]);
                if (!equivalent(i, original[i], player.getPropertyString(KEYS[i]))) success = false;
            } catch (RuntimeException e) { success = false;
            } catch (LinkageError e) { success = false; }
        }
        return success;
    }

    private static boolean equivalent(int index, String expected, String actual) {
        if (expected.equals(actual)) return true;
        if (index != 3) return false;
        Double left = finiteNumber(expected), right = finiteNumber(actual);
        return left != null && right != null && Math.abs(left - right) <= 0.001;
    }

    private static Double finiteNumber(String value) {
        if (value == null) return null;
        try {
            Double number = Double.valueOf(value);
            return number.isNaN() || number.isInfinite() ? null : number;
        } catch (NumberFormatException e) { return null; }
    }

    private static String readString(MPVLib player, String key) {
        if (player == null) return "";
        try {
            String value = player.getPropertyString(key);
            return value == null ? "" : value;
        } catch (RuntimeException e) { return "";
        } catch (LinkageError e) { return ""; }
    }

    private static String status(MPVLib player, String state, boolean configured) {
        return status(player, state, configured, "");
    }

    private static String status(MPVLib player, String state, boolean configured, String error) {
        Boolean active = null;
        Integer frames = null;
        Double fps = null;
        if (player != null) {
            try { active = player.getPropertyBoolean("display-sync-active");
            } catch (RuntimeException e) { /* unsupported or player unavailable */
            } catch (LinkageError e) { /* JNI unavailable */ }
            try { frames = player.getPropertyInt("interpolated-vo-frames");
            } catch (RuntimeException e) { /* unavailable */
            } catch (LinkageError e) { /* unavailable */ }
            try { fps = player.getPropertyDouble("estimated-display-fps");
            } catch (RuntimeException e) { /* unavailable */
            } catch (LinkageError e) { /* unavailable */ }
        }
        if (fps != null && (fps.isNaN() || fps.isInfinite())) fps = null;
        return "{\"state\":" + quote(state)
                + ",\"configured\":" + configured
                + ",\"video_sync\":" + quote(readString(player, "video-sync"))
                + ",\"interpolation\":" + quote(readString(player, "interpolation"))
                + ",\"display_sync_active\":" + active
                + ",\"interpolated_frames\":" + frames
                + ",\"override_display_fps\":" + finiteNumber(readString(player, "override-display-fps"))
                + ",\"display_fps\":" + fps
                + (error.length() == 0 ? "" : ",\"error\":" + quote(error)) + "}";
    }

    private static String quote(String value) {
        StringBuilder result = new StringBuilder("\"");
        for (int i = 0; i < value.length(); i++) {
            char ch = value.charAt(i);
            if (ch == '"' || ch == '\\') result.append('\\').append(ch);
            else if (ch < 32 || (ch >= 0xd800 && ch <= 0xdfff)) {
                String hex = Integer.toHexString(ch);
                result.append("\\u");
                for (int j = hex.length(); j < 4; j++) result.append('0');
                result.append(hex);
            } else result.append(ch);
        }
        return result.append('"').toString();
    }
}
