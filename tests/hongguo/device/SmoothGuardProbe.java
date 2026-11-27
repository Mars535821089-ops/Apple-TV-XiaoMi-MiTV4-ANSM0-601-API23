package ai.mars.hongguo;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;

/** Isolated API23 execution of real APK guards; never creates a native player. */
public final class SmoothGuardProbe {
    private static Object unsafe;
    private static Method allocate;
    private static Class<?> bridgeClass, sessionClass, playerClass;
    private static Boolean preference;
    private static int checks;

    private static Object instance(Class<?> type) throws Exception {
        return allocate.invoke(unsafe, type);
    }
    private static void set(Object object, String field, Object value) throws Exception {
        Field f = object.getClass().getDeclaredField(field); f.setAccessible(true); f.set(object,value);
    }
    private static Object get(Object object, String field) throws Exception {
        Field f = object.getClass().getDeclaredField(field); f.setAccessible(true); return f.get(object);
    }
    private static Object fresh() throws Exception {
        Object bridge = instance(bridgeClass), session = instance(sessionClass), player = instance(playerClass);
        set(bridge,"generation",Long.valueOf(7)); set(session,"generation",Long.valueOf(7));
        set(bridge,"session",session); set(session,"player",player); set(bridge,"player",player);
        set(session,"outputReady",Boolean.TRUE);
        Class<?> fenceClass = Class.forName("rocks.aston.hongguotv.MpvStopFence");
        Constructor<?> constructor = fenceClass.getDeclaredConstructor(); constructor.setAccessible(true);
        set(bridge,"stopFence",constructor.newInstance());
        Class<?> prefs = Class.forName("android.content.SharedPreferences");
        Object preferences = Proxy.newProxyInstance(prefs.getClassLoader(),new Class<?>[]{prefs},new InvocationHandler() {
            public Object invoke(Object proxy,Method method,Object[] args) {
                if (method.getName().equals("getBoolean")) {
                    if (!"mars_smooth_motion".equals(args[0])) throw new AssertionError("wrong preference key");
                    return preference == null ? args[1] : preference;
                }
                throw new AssertionError("unexpected preference call " + method.getName());
            }
        });
        set(bridge,"preferences",preferences); set(bridge,"marsSmoothStatus","sentinel");
        return bridge;
    }
    private static void unchanged(Object bridge,String label) throws Exception {
        ((Runnable)bridge).run();
        if (!"sentinel".equals(get(bridge,"marsSmoothStatus"))) throw new AssertionError(label);
        checks++;
    }
    public static void main(String[] args) {
        try {
            if (args.length == 3) {
                Class<?> loaderType = Class.forName("dalvik.system.PathClassLoader");
                Constructor<?> constructor = loaderType.getConstructor(String.class,String.class,ClassLoader.class);
                ClassLoader loader = (ClassLoader)constructor.newInstance(args[0]+":"+args[2],args[1],ClassLoader.getSystemClassLoader().getParent());
                Class<?> probe = Class.forName(SmoothGuardProbe.class.getName(),true,loader);
                probe.getMethod("main",String[].class).invoke(null,(Object)new String[]{"owned-loader"});
                return;
            }
            test(); System.out.println("PASS: actual API23 APK smoothing guards " + checks + " checks; no native player/media created");
        }
        catch(Throwable failure) { System.err.println("FAIL: " + failure); System.exit(2); }
    }
    private static void test() throws Exception {
        bridgeClass = Class.forName("rocks.aston.hongguotv.MpvPlayerBridge");
        if (!Runnable.class.isAssignableFrom(bridgeClass)) throw new AssertionError("default-off smoothing bridge is missing");
        bridgeClass.getMethod("smoothMotionEnabled"); bridgeClass.getMethod("smoothMotionStatus");
        bridgeClass.getMethod("setSmoothMotionEnabled",boolean.class); bridgeClass.getMethod("requestSmoothMotionStatus");
        Class<?> unsafeClass = Class.forName("sun.misc.Unsafe");
        for (Field f : unsafeClass.getDeclaredFields()) {
            if (f.getType() == unsafeClass && java.lang.reflect.Modifier.isStatic(f.getModifiers())) {
                f.setAccessible(true); unsafe = f.get(null); if (unsafe != null) break;
            }
        }
        if (unsafe == null) throw new AssertionError("isolated allocation unavailable");
        allocate = unsafeClass.getMethod("allocateInstance",Class.class);
        sessionClass = Class.forName("rocks.aston.hongguotv.MpvPlayerBridge$Session");
        playerClass = Class.forName("rocks.aston.hongguotv.MPVLib");
        preference = null;
        Object bridge = fresh();
        if (!Boolean.FALSE.equals(bridgeClass.getMethod("smoothMotionEnabled").invoke(bridge))) throw new AssertionError("preference must default OFF");
        checks++;
        preference = Boolean.TRUE;
        bridge = fresh(); set(bridge,"destroyed",Boolean.TRUE); unchanged(bridge,"destroyed owner touched player");
        bridge = fresh(); set(bridge,"background",Boolean.TRUE); unchanged(bridge,"background owner touched player");
        bridge = fresh(); set(bridge,"session",null); unchanged(bridge,"missing session enabled smoothing");
        bridge = fresh(); set(bridge,"generation",Long.valueOf(8)); unchanged(bridge,"old generation enabled smoothing");
        bridge = fresh(); set(get(bridge,"session"),"terminal",Boolean.TRUE); unchanged(bridge,"terminal source enabled smoothing");
        bridge = fresh(); set(bridge,"player",instance(playerClass)); unchanged(bridge,"different player owner configured");
        bridge = fresh(); set(get(bridge,"stopFence"),"active",Boolean.TRUE); unchanged(bridge,"stop fence touched player");
        bridge = fresh(); set(bridge,"player",null); unchanged(bridge,"absent player touched JNI");
        preference = Boolean.FALSE;
        bridge = fresh(); ((Runnable)bridge).run();
        if (!String.valueOf(get(bridge,"marsSmoothStatus")).contains("\"state\":\"off\"")) throw new AssertionError("valid OFF request did not reach controller");
        checks++;
        bridge = fresh(); set(get(bridge,"session"),"terminal",Boolean.TRUE);
        set(bridge,"marsSmoothPlayer",get(bridge,"player")); ((Runnable)bridge).run();
        if (!String.valueOf(get(bridge,"marsSmoothStatus")).contains("\"state\":\"off\"")) throw new AssertionError("OFF restoration trapped behind failed renderer");
        checks++;
    }
}
