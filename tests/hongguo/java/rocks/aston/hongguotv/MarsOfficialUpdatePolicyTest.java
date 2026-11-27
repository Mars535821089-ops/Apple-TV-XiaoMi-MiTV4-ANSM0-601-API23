package rocks.aston.hongguotv;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Locale;

/** Host-only tests: no network, Android, package installer, or official app state. */
public final class MarsOfficialUpdatePolicyTest {
    private static int checks;
    private static Class<?> policy;
    private static final String SHA = "b0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec";
    private static final String OTHER_SHA = "a0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec";
    private static final String URL = "https://github.com/aston314/hongguo-tv-releases/releases/download/v0.2.184/hongguo-tv-mpv-0.2.184.apk";
    private static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }
    // Reflection lets RED report the missing production contract as an assertion,
    // while also verifying the exact public static ABI consumed by the updater.
    private static Object call(String name, Class<?>[] types, Object... args) {
        try {
            Method method = policy.getMethod(name, types);
            check(java.lang.reflect.Modifier.isStatic(method.getModifiers()), name + " must be static");
            return method.invoke(null, args);
        } catch (InvocationTargetException e) {
            Throwable cause = e.getCause();
            if (cause instanceof RuntimeException) throw (RuntimeException) cause;
            if (cause instanceof Error) throw (Error) cause;
            throw new AssertionError(cause);
        } catch (ReflectiveOperationException e) {
            throw new AssertionError("Missing required public policy API: " + name, e);
        }
    }
    private static final class Metadata {
        String pkg = "rocks.aston.hongguotv.mpv";
        int code = 134;
        String name = "0.2.184";
        int minSdk = 23;
        long bytes = 15000000;
        String sha = SHA;
        String url = URL;
        String developerPkg = "rocks.aston.hongguotv.mpv.mars";
        int baseCode = 134;
        String developerName = "0.2.184-mars-dev2";
        void validate() {
            call("validate", new Class<?>[] {String.class, int.class, String.class, int.class,
                long.class, String.class, String.class, String.class, int.class, String.class},
                pkg, code, name, minSdk, bytes, sha, url, developerPkg, baseCode, developerName);
        }
    }
    private static void rejected(Metadata m, String reason) {
        boolean rejected = false;
        try { m.validate(); }
        catch (IllegalArgumentException e) {
            rejected = true;
            check(e.getMessage() != null && e.getMessage().matches("(?s).*[\\u4e00-\\u9fff].*"),
                  "Validation errors must explain the invalid metadata in Chinese");
        }
        check(rejected, reason);
    }
    private static String baseline(String name) {
        return (String) call("baselineVersion", new Class<?>[] {String.class}, name);
    }
    private static String key(String name, String sha) {
        return (String) call("releaseKey", new Class<?>[] {String.class, String.class}, name, sha);
    }
    private static boolean newer(String name, String sha, String base, String baseSha) {
        return (Boolean) call("newer", new Class<?>[] {String.class, String.class, String.class, String.class}, name, sha, base, baseSha);
    }
    public static void main(String[] args) {
        try { policy = Class.forName("rocks.aston.hongguotv.MarsOfficialUpdatePolicy"); }
        catch (ClassNotFoundException e) { throw new AssertionError("Official detection policy is missing; developer identity must remain separate", e); }
        Metadata m = new Metadata(); m.validate();
        m.minSdk = 35; m.validate(); // A notification is valid even when this TV cannot install it.
        m.code = 1; m.baseCode = 999; m.validate(); // No developer install/version-code comparison.
        m = new Metadata(); m.bytes = 1; m.validate();
        m.bytes = 100L * 1024 * 1024; m.sha = SHA.toUpperCase(Locale.ROOT); m.validate();
        m.developerName = "0.2.184-mars-preview1"; m.validate();
        // Detection never downloads or allocates the APK; installer limits must
        // not hide future official releases with richer, larger assets.
        m.bytes = 100L * 1024 * 1024 + 1; m.validate();
        m.bytes = Long.MAX_VALUE; m.validate();
        for (String pkg : new String[] {null, "", "rocks.aston.hongguotv.mpv.mars", "rocks.aston.hongguotv", "rocks.aston.hongguotv.mpv.extra"}) {
            m = new Metadata(); m.pkg = pkg; rejected(m, "Only the author's MPV package can supply official notifications");
        }
        for (String pkg : new String[] {null, "", "rocks.aston.hongguotv.mpv", "rocks.aston.hongguotv.mpv.mars.extra"}) {
            m = new Metadata(); m.developerPkg = pkg; rejected(m, "Never impersonate the official app or another developer package");
        }
        for (int value : new int[] {0, -1}) {
            m = new Metadata(); m.code = value; rejected(m, "Positive official version code required");
            m = new Metadata(); m.baseCode = value; rejected(m, "Positive baseline version code required");
        }
        m = new Metadata(); m.minSdk = 22; rejected(m, "Metadata must meet API23 floor");
        for (long bytes : new long[] {Long.MIN_VALUE, -1, 0}) {
            m = new Metadata(); m.bytes = bytes; rejected(m, "Invalid official APK size");
        }
        for (String sha : new String[] {null, "", SHA.substring(1), SHA + "0", "g" + SHA.substring(1), SHA + "\n"}) {
            m = new Metadata(); m.sha = sha; rejected(m, "Strict SHA256 required");
        }
        for (String name : new String[] {null, "", "v0.2.184", "0.2", "0.2.184-dev2", "00.2.184", "0.02.184", "0.2.0184", "-1.2.3", "0.2.184\n", "999999999999999999999999999999999999999999999999999999999999999999999.2.1"}) {
            m = new Metadata(); m.name = name; rejected(m, "Official version must be canonical numeric X.Y.Z");
        }
        for (String name : new String[] {null, "", "0.2.184", "0.2.184-mars-dev0", "0.2.184-mars-preview0", "0.2.184-mars-dev01", "v0.2.184-mars-dev2", "0.2.184-mars-prod2", "0.2.184-mars-dev2\n", "00.2.184-mars-dev2"}) {
            m = new Metadata(); m.developerName = name; rejected(m, "Developer version must expose its genuine baseline and build identity");
            boolean failed = false;
            try { baseline(name); } catch (IllegalArgumentException e) { failed = true; }
            check(failed, "Malformed developer baseline must not be guessed");
        }
        String[] urls = {null, "", URL.replace("https:", "http:"), URL.replace("github.com", "github.com.evil.test"),
            URL.replace("github.com", "user@github.com"), URL.replace("github.com", "github.com:443"), URL.replace("github.com", "github.com:"), URL + "?x=1", URL + "#x",
            URL.replace("aston314", "other"), URL.replace("v0.2.184/", "v0.2.185/"),
            URL.replace("mpv-0.2.184.apk", "mpv-0.2.185.apk"), URL.replace("mpv-", "web-"),
            URL.replace("releases/download/", "releases/download/../download/"), URL.replace("v0.2.184", "v0%2e2.184"), URL + "/"};
        for (String url : urls) { m = new Metadata(); m.url = url; rejected(m, "URL must identify exactly the author's release asset"); }
        check("0.2.184".equals(baseline("0.2.184-mars-dev2")), "Extract exact upstream baseline");
        check("12.30.400".equals(baseline("12.30.400-mars-preview17")), "Preview preserves upstream baseline");
        check(newer("0.2.10", SHA, "0.2.9", SHA), "Compare patch numerically");
        check(!newer("0.2.9", OTHER_SHA, "0.2.10", SHA), "Older release is not newer even with another hash");
        check(newer("0.10.0", SHA, "0.9.999", SHA), "Compare minor numerically");
        check(newer("10.0.0", SHA, "9.999.999", SHA), "Compare major numerically");
        check(newer("99999999999999999999.0.0", SHA, "9.0.0", SHA), "Numeric ordering must not overflow");
        check(!newer("0.2.184", SHA.toUpperCase(Locale.ROOT), "0.2.184", SHA), "Equal bytes ignore SHA case");
        check(newer("0.2.184", OTHER_SHA, "0.2.184", SHA), "Replacement APK at same tag must notify");
        for (String invalid : new String[] {null, "", "v0.2.184", "0.2.184-mars-dev2", "00.2.184"}) {
            check(!newer(invalid, SHA, "0.2.184", SHA), "Invalid official version cannot claim newer");
            check(!newer("0.2.185", SHA, invalid, SHA), "Unknown baseline cannot claim newer");
        }
        check(!newer("0.2.185", "bad", "0.2.184", SHA), "Invalid official SHA cannot claim newer");
        check(!newer("0.2.185", SHA, "0.2.184", null), "Unknown baseline SHA cannot claim newer");
        check(("0.2.184:" + SHA).equals(key("0.2.184", SHA.toUpperCase(Locale.ROOT))), "Release dismissal key normalizes hash case");
        check(!key("0.2.184", SHA).equals(key("0.2.184", OTHER_SHA)), "Replacing bytes escapes previous dismissal");
        check(!key("0.2.184", SHA).equals(key("0.2.185", SHA)), "Different tag has a different dismissal key");
        for (String[] bad : new String[][] {{null, SHA}, {"v0.2.184", SHA}, {"0.2.184", "bad"}, {"0.2.184", null}}) {
            boolean failed = false;
            try { key(bad[0], bad[1]); } catch (IllegalArgumentException e) { failed = true; }
            check(failed, "Malformed release cannot have a dismissal key");
        }
        System.out.println("MarsOfficialUpdatePolicyTest: " + checks + " checks passed");
    }
}
