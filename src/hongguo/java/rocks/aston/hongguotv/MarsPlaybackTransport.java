package rocks.aston.hongguotv;

/** Pure transport decisions and display geometry, with no Android/JNI side effects. */
public final class MarsPlaybackTransport {
    private MarsPlaybackTransport() {}

    public static boolean nativeDesired(String model, String mode, boolean softwareFallback,
            boolean smoothing, boolean transportFallback) {
        return "MiTV4-ANSM0".equals(model) && "mpv_auto".equals(mode)
                && !softwareFallback && !smoothing && !transportFallback;
    }

    public static boolean shouldHandoff(boolean current, boolean openRequested, boolean loaded,
            String actualVo, boolean desiredNative) {
        if (!current || !openRequested || !loaded) return false;
        if ("gpu".equals(actualVo)) return desiredNative;
        if ("mediacodec_embed".equals(actualVo)) return !desiredNative;
        return false;
    }

    public static boolean retryGpu(boolean current, boolean nativeRequested,
            boolean alreadyFallback, String failureKind) {
        if (!current || !nativeRequested || alreadyFallback) return false;
        return "initialization".equals(failureKind) || "output_timeout".equals(failureKind)
                || "player".equals(failureKind) || "decode".equals(failureKind)
                || "early_end_file".equals(failureKind) || "native_output".equals(failureKind)
                || "media".equals(failureKind);
    }

    public static double resumePosition(Double nativeSeconds, long savedMillis, boolean positionTrusted) {
        // Startup's zero is not authoritative until the caller confirms position trust.
        if (positionTrusted && nativeSeconds != null && !nativeSeconds.isNaN()
                && !nativeSeconds.isInfinite() && nativeSeconds >= 0.0) return nativeSeconds;
        return Math.max(0L, savedMillis) / 1000.0;
    }

    public static int[] contain(int parentW, int parentH, int logicalDisplayW, int logicalDisplayH) {
        if (parentW <= 0 || parentH <= 0 || logicalDisplayW <= 0 || logicalDisplayH <= 0) return null;
        // Both products fit in long even for Integer.MAX_VALUE dimensions.
        // Logical dimensions already include source aspect/PAR/rotation correction.
        long widthProduct = (long) parentW * logicalDisplayH;
        long heightProduct = (long) parentH * logicalDisplayW;
        if (widthProduct <= heightProduct) {
            int height = (int) Math.max(1L, Math.min((long) parentH,
                    (widthProduct + logicalDisplayW / 2L) / logicalDisplayW));
            return new int[] {parentW, height};
        }
        int width = (int) Math.max(1L, Math.min((long) parentW,
                (heightProduct + logicalDisplayH / 2L) / logicalDisplayH));
        return new int[] {width, parentH};
    }
}
