package ai.mars.hongguo;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

/** Actual API23 classes and original queue boundary; no player, media or window is created. */
public final class TransportGuardProbe {
    private static int checks;
    private static Class<?> bridgeType, sessionType, jsonType;
    private static boolean smoothing;

    private static Object get(Object value, String name) throws Exception {
        Field field = value.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(value);
    }
    private static void set(Object value, String name, Object data) throws Exception {
        Field field = value.getClass().getDeclaredField(name);
        field.setAccessible(true);
        field.set(value, data);
    }
    private static Object construct(Class<?> type) throws Exception {
        Constructor<?> constructor = type.getDeclaredConstructor();
        constructor.setAccessible(true);
        return constructor.newInstance();
    }
    private static Method method(Class<?> owner, String name, Class<?>... parameters) throws Exception {
        Method method = owner.getDeclaredMethod(name, parameters);
        method.setAccessible(true);
        return method;
    }
    private static void check(boolean value, String label) {
        if (!value) throw new AssertionError(label);
        checks++;
    }
    private static Object json(String text) throws Exception {
        return jsonType.getConstructor(String.class).newInstance(text);
    }
    private static Object value(Object json, String key) throws Exception {
        return method(jsonType, "get", String.class).invoke(json, key);
    }
    private static Object fresh() throws Exception {
        Object bridge = method(SmoothGuardProbe.class, "fresh").invoke(null);
        Object session = get(bridge, "session");
        Class<?> mode = Class.forName("rocks.aston.hongguotv.MpvDecodeMode");
        Field automatic = mode.getDeclaredField("AUTOMATIC");
        automatic.setAccessible(true);
        set(session, "mode", automatic.get(null));
        set(session, "data", json("{\"source\":\"http://127.0.0.1/minireel-proxy/media/aaaaaaaaaaaaaaaaaaaaaaaa.mp4\","
                + "\"quality\":\"1080P\",\"retained\":\"unchanged\",\"speed\":1,\"paused\":false}"));
        set(session, "id", "probe-source");
        set(session, "source", "http://127.0.0.1/minireel-proxy/media/aaaaaaaaaaaaaaaaaaaaaaaa.mp4");
        set(session, "position", Long.valueOf(7000));
        set(session, "wantsPlay", Boolean.FALSE);
        set(session, "fallbackReason", "");
        Class<?> output = Class.forName("rocks.aston.hongguotv.MpvOutputState");
        set(session, "output", construct(output));
        set(bridge, "speed", Double.valueOf(2.5));
        Class<?> prefs = Class.forName("android.content.SharedPreferences");
        Object preferences = Proxy.newProxyInstance(prefs.getClassLoader(), new Class<?>[]{prefs}, new InvocationHandler() {
            public Object invoke(Object proxy, Method call, Object[] args) {
                if (call.getName().equals("getBoolean") && "mars_smooth_motion".equals(args[0])) return smoothing;
                if (call.getName().equals("getString") && "mpv_decode_mode".equals(args[0])) return "mpv_auto";
                throw new AssertionError("Unexpected preference access: " + call.getName());
            }
        });
        set(bridge, "preferences", preferences);
        return bridge;
    }
    private static void queueBoundary(Object bridge) throws Exception {
        Class<?> looper = Class.forName("android.os.Looper");
        if (looper.getMethod("getMainLooper").invoke(null) == null)
            looper.getMethod("prepareMainLooper").invoke(null);
        Field green = bridgeType.getDeclaredField("greenFrameProbe");
        set(bridge, "greenFrameProbe", construct(green.getType()));
        Field transition = bridgeType.getDeclaredField("transition");
        set(bridge, "transition", construct(transition.getType()));
        set(get(bridge, "stopFence"), "active", Boolean.TRUE);
    }
    private static Object pending(Object bridge) throws Exception {
        return get(get(bridge, "transition"), "pendingSession");
    }
    private static void earlyEnd(boolean stale) throws Exception {
        Object bridge = fresh(), session = get(bridge, "session");
        queueBoundary(bridge);
        Class<?> switchType = Class.forName("rocks.aston.hongguotv.MpvSourceSwitchState");
        Object sourceSwitch = construct(switchType);
        method(switchType, "begin", long.class).invoke(sourceSwitch, -1L);
        check(Boolean.TRUE.equals(method(switchType, "onStartFile", long.class).invoke(sourceSwitch, 9L)),
                "isolated source-entry setup");
        set(session, "sourceSwitch", sourceSwitch);
        set(session, "fileEntryId", Long.valueOf(9));
        set(get(session, "output"), "openRequested", Boolean.TRUE);
        Class<?> observerType = Class.forName("rocks.aston.hongguotv.MpvPlayerBridge$1");
        Object observer = method(SmoothGuardProbe.class, "instance", Class.class).invoke(null, observerType);
        set(observer, "this$0", bridge);
        Method end = null;
        for (Method candidate : observerType.getDeclaredMethods())
            if (candidate.getName().startsWith("lambda$endFile")) {
                if (end != null) throw new AssertionError("ambiguous original callback");
                end = candidate;
            }
        if (end == null) throw new AssertionError("missing original callback");
        end.setAccessible(true);
        end.invoke(observer, stale ? 8L : 9L, session, get(session, "player"), 4, -1);
        if (stale) {
            check(pending(bridge) == null, "stale EOF cannot recover a different source");
            check(Boolean.FALSE.equals(get(get(session, "output"), "endFileSeen")),
                    "stale EOF cannot rewrite current diagnostics");
        } else {
            Object queued = pending(bridge);
            check(queued != null, "accepted early error must queue original GPU source");
            check(Boolean.TRUE.equals(value(get(queued, "data"), "mars_transport_fallback")),
                    "accepted early error has one-time marker");
            check(((Integer) get(get(session, "output"), "endFileReason")).intValue() == 4
                    && ((Integer) get(get(session, "output"), "endFileError")).intValue() == -1,
                    "original EOF error evidence retained");
        }
    }
    private static void test() throws Exception {
        method(SmoothGuardProbe.class, "test").invoke(null);
        bridgeType = Class.forName("rocks.aston.hongguotv.MpvPlayerBridge");
        sessionType = Class.forName("rocks.aston.hongguotv.MpvPlayerBridge$Session");
        jsonType = Class.forName("org.json.JSONObject");
        Method wanted = method(bridgeType, "marsNativeDesired", sessionType);
        Method payload = method(bridgeType, "marsTransportPayload", sessionType);
        Method recover = method(bridgeType, "marsRecoverGpuTransport", sessionType, String.class);
        Object bridge = fresh(), session = get(bridge, "session");
        check(Boolean.TRUE.equals(wanted.invoke(bridge, session)), "MiTV AUTO defaults to native");
        smoothing = true;
        check(Boolean.FALSE.equals(wanted.invoke(bridge, session)), "smoothing retains GPU route");
        smoothing = false;
        set(session, "softwareFallback", Boolean.TRUE);
        check(Boolean.FALSE.equals(wanted.invoke(bridge, session)), "software recovery remains GPU");
        set(session, "softwareFallback", Boolean.FALSE);
        Object original = get(session, "data");
        Object copy = payload.invoke(bridge, session);
        check(copy != original, "payload must be cloned");
        check("1080P".equals(value(copy, "quality")) && "unchanged".equals(value(copy, "retained")),
                "quality and unrelated data retained");
        check(((Number) value(copy, "speed")).doubleValue() == 2.5, "current selected speed retained");
        check(Boolean.TRUE.equals(value(copy, "paused")), "paused intent retained");
        check(((Number) value(copy, "start_position")).doubleValue() == 7.0, "startup saved position retained");
        check(Boolean.FALSE.equals(recover.invoke(bridge, session, "network")), "network error not relabelled");

        // Exercise the original already-fenced queue branch on isolated objects.
        // This verifies actual payload/argument binding, not live codec recovery.
        queueBoundary(bridge);
        check(Boolean.TRUE.equals(recover.invoke(bridge, session, "native_output")), "transport recovery queued");
        Object queued = pending(bridge), data = get(queued, "data");
        check("probe-source".equals(get(queued, "id")) && get(session, "source").equals(get(queued, "source")),
                "same source and adapter id");
        check(Boolean.TRUE.equals(value(data, "mars_transport_fallback")), "bounded recovery marker queued");
        check("native_output".equals(value(data, "mars_transport_reason")), "literal reason retained");
        check(((Number) value(data, "speed")).doubleValue() == 2.5 && Boolean.TRUE.equals(value(data, "paused")),
                "recovery speed and pause preserved");
        check(!((Boolean) method(jsonType, "has", String.class).invoke(original, "mars_transport_fallback")),
                "original source data unmodified");
        check(Boolean.FALSE.equals(wanted.invoke(bridge, queued)), "fallback source cannot loop into native");

        bridge = fresh();
        queueBoundary(bridge);
        session = get(bridge, "session");
        copy = payload.invoke(bridge, session);
        method(bridgeType, "requestStop", String.class, String.class, jsonType, boolean.class, String.class)
                .invoke(bridge, "probe-source", get(session, "source"), copy, true, "retained-software-reason");
        queued = pending(bridge);
        check(Boolean.TRUE.equals(get(queued, "softwareFallback"))
                && "retained-software-reason".equals(get(queued, "fallbackReason")),
                "original five-argument queue preserves software recovery");
        check(Boolean.FALSE.equals(wanted.invoke(bridge, queued)), "queued software source remains GPU");

        // Both real renderer types still require all original readiness guards.
        Class<?> outputType = Class.forName("rocks.aston.hongguotv.MpvOutputState");
        Object output = construct(outputType);
        for (String name : new String[]{"loaded", "attached", "restarted", "configured"})
            set(output, name, Boolean.TRUE);
        for (String name : new String[]{"width", "height", "surfaceWidth", "surfaceHeight"})
            set(output, name, Integer.valueOf(1080));
        Method ready = method(outputType, "ready", boolean.class);
        for (String vo : new String[]{"gpu", "mediacodec_embed"}) {
            set(output, "vo", vo);
            check(Boolean.TRUE.equals(ready.invoke(output, true)), "supported output ready");
            check(Boolean.FALSE.equals(ready.invoke(output, false)), "surface validity preserved");
        }
        set(output, "vo", "unknown");
        check(Boolean.FALSE.equals(ready.invoke(output, true)), "unknown output never accepted");
        earlyEnd(true);
        earlyEnd(false);
    }
    public static void main(String[] args) {
        try {
            if (args.length == 3) {
                Class<?> loaderType = Class.forName("dalvik.system.PathClassLoader");
                Constructor<?> constructor = loaderType.getConstructor(String.class, String.class, ClassLoader.class);
                ClassLoader loader = (ClassLoader) constructor.newInstance(args[0] + ":" + args[2], args[1],
                        ClassLoader.getSystemClassLoader().getParent());
                Class<?> probe = Class.forName(TransportGuardProbe.class.getName(), true, loader);
                probe.getMethod("main", String[].class).invoke(null, (Object) new String[]{"owned-loader"});
                return;
            }
            test();
            System.out.println("PASS: actual API23 transport policy and isolated original queue "
                    + checks + " checks; no native player/media/window created");
        } catch (Throwable failure) {
            failure.printStackTrace();
            System.err.println("FAIL: " + failure);
            System.exit(2);
        }
    }
}
