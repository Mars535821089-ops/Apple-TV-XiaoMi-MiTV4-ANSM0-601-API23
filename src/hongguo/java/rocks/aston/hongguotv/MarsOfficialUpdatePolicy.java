package rocks.aston.hongguotv;

import java.net.URI;
import java.net.URISyntaxException;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Validates the author's release metadata for developer-build notifications only.
 * This policy grants no permission to download, install, or replace either app.
 * The official package and the genuine developer package remain distinct.
 */
public final class MarsOfficialUpdatePolicy {
    private static final String OFFICIAL_PACKAGE = "rocks.aston.hongguotv.mpv";
    private static final String DEVELOPER_PACKAGE = "rocks.aston.hongguotv.mpv.mars";
    private static final String CORE = "(?:0|[1-9][0-9]*)\\.(?:0|[1-9][0-9]*)\\.(?:0|[1-9][0-9]*)";
    private static final Pattern VERSION = Pattern.compile(CORE);
    private static final Pattern DEVELOPER_VERSION = Pattern.compile("(" + CORE + ")-mars-(?:dev|preview)[1-9][0-9]*");
    private static final Pattern SHA256 = Pattern.compile("[0-9a-fA-F]{64}");

    private MarsOfficialUpdatePolicy() { }

    public static void validate(String officialPackage, int code, String officialName,
                                int minSdk, long bytes, String sha, String download,
                                String actualDeveloperPackage, int baseCode,
                                String developerName) {
        if (!OFFICIAL_PACKAGE.equals(officialPackage)) {
            throw new IllegalArgumentException("官方发布包名不匹配，不能作为作者更新提示");
        }
        if (!DEVELOPER_PACKAGE.equals(actualDeveloperPackage)) {
            throw new IllegalArgumentException("开发版实际包名不匹配，不能冒充官方版身份");
        }
        baselineVersion(developerName);
        if (baseCode <= 0) throw new IllegalArgumentException("开发版基线版本号必须为正数");
        if (code <= 0) throw new IllegalArgumentException("官方发布版本号必须为正数");
        requireVersion(officialName);
        // A newer Android requirement is still meaningful news for the user.
        // Compatibility and adapted installation must be assessed separately.
        if (minSdk < 23) throw new IllegalArgumentException("官方发布最低系统元数据必须为 API23 或以上");
        // Notification metadata does not allocate or download this many bytes.
        // A download/install size ceiling would hide future official releases.
        if (bytes <= 0) throw new IllegalArgumentException("官方安装包大小必须为正数");
        requireSha(sha);
        String expectedPath = "/aston314/hongguo-tv-releases/releases/download/v" + officialName
            + "/hongguo-tv-mpv-" + officialName + ".apk";
        if (download == null || download.length() > 512) throw invalidUrl();
        try {
            URI uri = new URI(download);
            if (!"https".equals(uri.getScheme()) || !"github.com".equalsIgnoreCase(uri.getHost())
                || !"github.com".equalsIgnoreCase(uri.getRawAuthority())
                || uri.getRawUserInfo() != null || uri.getPort() != -1
                || uri.getRawQuery() != null || uri.getRawFragment() != null
                || !expectedPath.equals(uri.getRawPath())) {
                throw invalidUrl();
            }
        } catch (URISyntaxException e) {
            throw invalidUrl();
        }
    }

    /** Extracts a validated upstream baseline without disguising the dev identity. */
    public static String baselineVersion(String developerName) {
        if (developerName == null || developerName.length() > 96) throw invalidDeveloperVersion();
        Matcher match = DEVELOPER_VERSION.matcher(developerName);
        if (!match.matches() || !validVersion(match.group(1))) throw invalidDeveloperVersion();
        return match.group(1);
    }

    /** Unknown or malformed metadata cannot establish that a release is newer. */
    public static boolean newer(String officialName, String officialSha,
                                String baselineName, String baselineSha) {
        if (!validVersion(officialName) || !validVersion(baselineName)
            || !validSha(officialSha) || !validSha(baselineSha)) return false;
        String[] official = officialName.split("\\.");
        String[] baseline = baselineName.split("\\.");
        for (int i = 0; i < 3; i++) {
            // Canonical unsigned decimals compare numerically without int overflow.
            int order = Integer.compare(official[i].length(), baseline[i].length());
            if (order == 0) order = official[i].compareTo(baseline[i]);
            if (order != 0) return order > 0;
        }
        return !officialSha.equalsIgnoreCase(baselineSha);
    }

    /** A replacement APK at the same tag must not inherit an earlier dismissal. */
    public static String releaseKey(String officialName, String sha) {
        requireVersion(officialName);
        requireSha(sha);
        return officialName + ":" + sha.toLowerCase(Locale.ROOT);
    }

    private static boolean validVersion(String name) {
        return name != null && name.length() <= 64 && VERSION.matcher(name).matches();
    }
    private static boolean validSha(String sha) {
        return sha != null && SHA256.matcher(sha).matches();
    }
    private static void requireVersion(String name) {
        if (!validVersion(name)) throw new IllegalArgumentException("官方版本名称必须为规范的数字 X.Y.Z，长度不超过 64");
    }
    private static void requireSha(String sha) {
        if (!validSha(sha)) throw new IllegalArgumentException("官方安装包 SHA256 必须为 64 位十六进制摘要");
    }
    private static IllegalArgumentException invalidDeveloperVersion() {
        return new IllegalArgumentException("开发版版本名称必须为 X.Y.Z-mars-devN 或 X.Y.Z-mars-previewN，N 为正整数");
    }
    private static IllegalArgumentException invalidUrl() {
        return new IllegalArgumentException("官方下载地址必须为作者 GitHub 对应版本的 HTTPS MPV 安装包，不得含账号、端口、查询或片段");
    }
}
