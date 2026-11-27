package rocks.aston.hongguotv;

/** Pure behavior regressions: output choice, recovery, resume and original aspect. */
public final class MarsPlaybackTransportTest {
    private static int checks;
    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) throw new AssertionError(message);
    }
    private static void position(Double seconds, long saved, boolean trusted, double want) {
        check(MarsPlaybackTransport.resumePosition(seconds, saved, trusted) == want,
                "Resume must preserve trusted position or saved initial position");
    }
    private static void size(int pw, int ph, int dw, int dh, int w, int h) {
        int[] actual = MarsPlaybackTransport.contain(pw, ph, dw, dh);
        check(actual != null && actual.length == 2 && actual[0] == w && actual[1] == h,
                "Contain dimensions for " + pw + "x" + ph + " and " + dw + "x" + dh);
    }
    public static void main(String[] args) {
        // A broad native default would break manual software and optional GPU blending.
        check(MarsPlaybackTransport.nativeDesired("MiTV4-ANSM0", "mpv_auto", false, false, false),
                "The confirmed TV's ordinary auto path must select native Surface");
        for (String model : new String[] {null, "", "OtherTV", "mitv4-ansm0"}) {
            check(!MarsPlaybackTransport.nativeDesired(model, "mpv_auto", false, false, false),
                    "Native choice must remain model scoped");
        }
        for (String mode : new String[] {null, "", "mpv_software", "mpv_sw", "system", "MPV_AUTO"}) {
            check(!MarsPlaybackTransport.nativeDesired("MiTV4-ANSM0", mode, false, false, false),
                    "Explicit non-auto choice must be retained");
        }
        for (int mask = 1; mask < 8; mask++) {
            check(!MarsPlaybackTransport.nativeDesired("MiTV4-ANSM0", "mpv_auto",
                    (mask & 1) != 0, (mask & 2) != 0, (mask & 4) != 0),
                    "Software, smoothing and transport fallback each retain GPU path");
        }
        for (String vo : new String[] {"gpu", "mediacodec_embed"}) {
            boolean nativeVo = "mediacodec_embed".equals(vo);
            for (boolean desired : new boolean[] {false, true}) {
                check(MarsPlaybackTransport.shouldHandoff(true, true, true, vo, desired)
                        == (nativeVo != desired), "Only changed transport needs handoff");
                check(!MarsPlaybackTransport.shouldHandoff(false, true, true, vo, desired), "Stale player cannot handoff");
                check(!MarsPlaybackTransport.shouldHandoff(true, false, true, vo, desired), "Unrequested open cannot handoff");
                check(!MarsPlaybackTransport.shouldHandoff(true, true, false, vo, desired), "Startup cannot trigger reload loop");
            }
        }
        for (String vo : new String[] {null, "", "unknown", "null", "GPU"}) {
            for (boolean desired : new boolean[] {false, true}) {
                check(!MarsPlaybackTransport.shouldHandoff(true, true, true, vo, desired), "Unknown actual output cannot trigger reload");
            }
        }
        for (String kind : new String[] {"initialization", "output_timeout", "player", "decode", "early_end_file", "native_output", "media"}) {
            check(MarsPlaybackTransport.retryGpu(true, true, false, kind), "Known native failure can recover once: " + kind);
            check(!MarsPlaybackTransport.retryGpu(false, true, false, kind), "No stale-player retry");
            check(!MarsPlaybackTransport.retryGpu(true, false, false, kind), "No GPU-to-GPU retry");
            check(!MarsPlaybackTransport.retryGpu(true, true, true, kind), "Fallback is one time");
        }
        for (String kind : new String[] {null, "", "source", "network", "unknown", "end_file", "Decode", "initialization_extra"}) {
            check(!MarsPlaybackTransport.retryGpu(true, true, false, kind), "Unclassified/source failures cannot change transport");
        }
        position(0.0, 98765, true, 0.0);
        position(12.125, 98765, true, 12.125);
        position(0.0, 98765, false, 98.765);
        position(12.125, 98765, false, 98.765);
        for (Double invalid : new Double[] {null, -1.0, Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY}) {
            position(invalid, 98765, true, 98.765);
            position(invalid, -123, true, 0.0);
        }
        position(null, Long.MAX_VALUE, false, Long.MAX_VALUE / 1000.0);
        position(Double.MAX_VALUE, 1000, true, Double.MAX_VALUE);
        position(0.0, Long.MIN_VALUE, false, 0.0);
        size(1920, 1080, 1920, 1080, 1920, 1080);
        size(1920, 1080, 1440, 1080, 1440, 1080);
        size(1920, 1080, 1080, 1920, 608, 1080);
        size(1080, 1920, 1920, 1080, 1080, 608);
        size(101, 99, 16, 9, 101, 57);
        size(99, 101, 9, 16, 57, 101);
        size(1920, 1080, Integer.MAX_VALUE, 1, 1920, 1);
        size(1920, 1080, 1, Integer.MAX_VALUE, 1, 1080);
        size(Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE, Integer.MAX_VALUE);
        size(Integer.MAX_VALUE, Integer.MAX_VALUE, 16, 9, Integer.MAX_VALUE, 1207959551);
        for (int[] dims : new int[][] {{0, 1080, 16, 9}, {1920, -1, 16, 9}, {1920, 1080, 0, 9}, {1920, 1080, 16, -1}}) {
            check(MarsPlaybackTransport.contain(dims[0], dims[1], dims[2], dims[3]) == null, "Unknown dimensions must wait, without guessed aspect");
        }
        // Cross-product residual independently checks <= half-pixel rounding plus min-one clamp.
        int[] values = {1, 2, 7, 99, 1080, 1920, Integer.MAX_VALUE};
        for (int pw : values) for (int ph : values) for (int dw : values) for (int dh : values) {
            int[] actual = MarsPlaybackTransport.contain(pw, ph, dw, dh);
            check(actual != null && actual.length == 2 && actual[0] >= 1 && actual[0] <= pw
                    && actual[1] >= 1 && actual[1] <= ph, "Contained surface never exceeds parent, even at int limits");
            check(actual[0] == pw || actual[1] == ph, "Contain fills one parent axis");
            long residual = Math.abs((long) actual[0] * dh - (long) actual[1] * dw);
            check(residual <= Math.max(dw, dh), "Aspect preserved within pixel rounding/clamping");
        }
        System.out.println("PASS: " + checks + " transport/contain assertions (pure Java; no live playback claim)");
    }
}
