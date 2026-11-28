package ai.mars.hongguo;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.HashMap;
import java.util.Map;

/** Isolated current/future publisher metadata; never accesses app preferences or network. */
public final class OfficialUpdateProbe {
    private static String BASE_SHA = "b0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec";
    private static String BASE_VERSION = "0.2.184", DEV_VERSION = "0.2.184-mars-dev2", FUTURE_VERSION = "0.2.185";
    private static int BASE_CODE = 134;
    private static Class<?> jsonType, manifestType, updaterType;
    private static int checks;
    private static Method method(Class<?> type, String name, Class<?>... arguments) throws Exception {
        Method method = type.getDeclaredMethod(name, arguments);
        method.setAccessible(true);
        return method;
    }
    private static void set(Object target, String name, Object value) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true); field.set(target, value);
    }
    private static Object get(Object target, String name) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true); return field.get(target);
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
    private static Object manifest(String name, int code, int minSdk, String sha) throws Exception {
        String text = "{\"schema\":1,\"variant\":\"mpv\",\"package_name\":\"rocks.aston.hongguotv.mpv\","
                + "\"version_name\":\"" + name + "\",\"version_code\":" + code + ",\"min_sdk\":" + minSdk
                + ",\"size\":48966183,\"sha256\":\"" + sha + "\",\"download_url\":"
                + "\"https://github.com/aston314/hongguo-tv-releases/releases/download/v" + name
                + "/hongguo-tv-mpv-" + name + ".apk\",\"release_notes\":\"Isolated release metadata test\"}";
        Constructor<?> constructor = manifestType.getDeclaredConstructor(jsonType, String.class);
        constructor.setAccessible(true);
        return constructor.newInstance(json(text), "rocks.aston.hongguotv.mpv.mars");
    }
    private static Object allocate(Class<?> type) throws Exception {
        Class<?> unsafeClass = Class.forName("sun.misc.Unsafe");
        Object unsafe = null;
        for (Field field : unsafeClass.getDeclaredFields())
            if (field.getType() == unsafeClass && java.lang.reflect.Modifier.isStatic(field.getModifiers())) {
                field.setAccessible(true); unsafe = field.get(null); if (unsafe != null) break;
            }
        return unsafeClass.getMethod("allocateInstance", Class.class).invoke(unsafe, type);
    }
    private static Object snapshot(Object updater, Object manifest, String state, boolean fresh) throws Exception {
        set(updater, "latest", manifest); set(updater, "state", state);
        set(updater, "message", "Original failure message");
        set(updater, "marsFreshOfficial", Boolean.valueOf(fresh));
        method(updaterType, "publish").invoke(updater);
        return json((String) get(updater, "snapshot"));
    }
    private static void test() throws Exception {
        jsonType = Class.forName("org.json.JSONObject");
        manifestType = Class.forName("rocks.aston.hongguotv.AppUpdater$Manifest");
        updaterType = Class.forName("rocks.aston.hongguotv.AppUpdater");
        Object config = allocate(updaterType);
        Object initial = snapshot(config, null, "idle", false);
        BASE_VERSION = String.valueOf(value(initial, "upstream_base_version"));
        BASE_SHA = String.valueOf(value(initial, "upstream_base_sha256"));
        DEV_VERSION = String.valueOf(value(initial, "current_version"));
        BASE_CODE = ((Number) value(initial, "current_code")).intValue();
        int dot = BASE_VERSION.lastIndexOf('.');
        FUTURE_VERSION = BASE_VERSION.substring(0, dot + 1) + (Integer.parseInt(BASE_VERSION.substring(dot + 1)) + 1);
        Object current = manifest(BASE_VERSION, BASE_CODE, 23, BASE_SHA);
        check("rocks.aston.hongguotv.mpv".equals(get(current, "packageName")),
                "official identity remains official");
        Object updater = allocate(updaterType);
        Object state = snapshot(updater, current, "current", true);
        check("current".equals(value(state, "state")), "live current publisher release");
        check(DEV_VERSION.equals(value(state, "current_version")), "real developer identity retained");
        check(Boolean.TRUE.equals(value(state, "watch_only"))
                && Boolean.TRUE.equals(value(state, "manual_install")), "notice-only capability");
        check(BASE_VERSION.equals(value(state, "upstream_base_version")), "explicit upstream baseline");
        state = snapshot(updater, current, "current", false);
        check("idle".equals(value(state, "state"))
                && !String.valueOf(value(state, "message")).contains("暂无新发布"), "cache never proves latest");
        state = snapshot(updater, current, "error", false);
        check("error".equals(value(state, "state")) && "Original failure message".equals(value(state, "message")),
                "failed check remains visible");
        String sha = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
        Object future = manifest(FUTURE_VERSION, BASE_CODE + 1, 23, sha);
        state = snapshot(updater, future, "current", true);
        check("available".equals(value(state, "state")) && FUTURE_VERSION.equals(value(state, "latest_version")),
                "future official release is detected without masquerading developer version");
        Object higherSdk = manifest(FUTURE_VERSION, BASE_CODE + 1, 24, sha);
        state = snapshot(updater, higherSdk, "current", true);
        check("incompatible".equals(value(state, "state")), "higher SDK is a notice, not lost metadata");
        check(Boolean.TRUE.equals(method(updaterType, "marsPromptState").invoke(updater)),
                "newer incompatible release can still notify when host permits");
        Object replacement = manifest(BASE_VERSION, BASE_CODE, 23, sha);
        state = snapshot(updater, replacement, "current", true);
        check("available".equals(value(state, "state")), "same-version replacement is detected");

        // Owned in-memory preferences only; this is not the app's private store.
        final Map<String, Object> saved = new HashMap<String, Object>();
        Class<?> prefs = Class.forName("android.content.SharedPreferences");
        Class<?> editorType = Class.forName("android.content.SharedPreferences$Editor");
        final Object[] editor = new Object[1];
        editor[0] = Proxy.newProxyInstance(editorType.getClassLoader(), new Class<?>[]{editorType},
                new InvocationHandler() {
                    public Object invoke(Object p, Method m, Object[] a) {
                        if (m.getName().equals("putString")) { saved.put((String) a[0], a[1]); return editor[0]; }
                        if (m.getName().equals("apply")) return null;
                        throw new AssertionError("Unexpected editor access: " + m.getName());
                    }
                });
        Object preferences = Proxy.newProxyInstance(prefs.getClassLoader(), new Class<?>[]{prefs},
                new InvocationHandler() {
                    public Object invoke(Object p, Method m, Object[] a) {
                        if (m.getName().equals("edit")) return editor[0];
                        if (m.getName().equals("getString")) return saved.containsKey(a[0]) ? saved.get(a[0]) : a[1];
                        throw new AssertionError("Unexpected preference access: " + m.getName());
                    }
                });
        set(updater, "preferences", preferences);
        snapshot(updater, future, "available", true);
        check(Boolean.FALSE.equals(method(updaterType, "marsDismissed").invoke(updater)), "new release not dismissed");
        method(updaterType, "defer", manifestType).invoke(updater, future);
        check(Boolean.TRUE.equals(method(updaterType, "marsDismissed").invoke(updater)), "release fingerprint dismissed");
        set(updater, "latest", manifest(FUTURE_VERSION, BASE_CODE + 1, 23, BASE_SHA));
        check(Boolean.FALSE.equals(method(updaterType, "marsDismissed").invoke(updater)), "replacement SHA not suppressed");
        // Unsafe allocated activity/worker fields are null: obsolete code paths
        // would fail here rather than accidentally launching or downloading.
        for (String blocked : new String[]{"beginDownload", "launchInstaller"})
            method(updaterType, blocked, manifestType).invoke(updater, future);
        check(Boolean.TRUE.equals(value(json((String) get(updater, "snapshot")), "watch_only")),
                "download/install entry points remain notification-only");
    }
    public static void main(String[] args) {
        try {
            if (args.length == 3) {
                Constructor<?> constructor = Class.forName("dalvik.system.PathClassLoader")
                        .getConstructor(String.class, String.class, ClassLoader.class);
                ClassLoader loader = (ClassLoader) constructor.newInstance(args[0] + ":" + args[2], args[1],
                        ClassLoader.getSystemClassLoader().getParent());
                Class<?> probe = Class.forName(OfficialUpdateProbe.class.getName(), true, loader);
                probe.getMethod("main", String[].class).invoke(null, (Object) new String[]{"owned-loader"});
                return;
            }
            test();
            System.out.println("PASS: actual API23 official-release watcher " + checks
                    + " checks; isolated metadata only; no app data/network/download/install");
        } catch (Throwable failure) {
            failure.printStackTrace();
            System.err.println("FAIL: " + failure);
            System.exit(2);
        }
    }
}
