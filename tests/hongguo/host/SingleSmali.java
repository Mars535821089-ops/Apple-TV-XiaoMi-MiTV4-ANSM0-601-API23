package ai.mars.hongguo.host;

import java.io.File;
import java.nio.file.Files;
import brut.androlib.smali.SmaliBuilder;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.writer.builder.DexBuilder;
import com.android.tools.smali.dexlib2.writer.io.FileDataStore;

/** Assemble one original class as an isolated negative control; never install it. */
public final class SingleSmali {
    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("source.smali output.dex");
        File output = new File(args[1]).getCanonicalFile();
        File volume = new File("/Volumes/Mars-私人服务器").getCanonicalFile();
        String root = new File(volume, "内置盘写入统一管理/01-编译与构建").getCanonicalPath() + File.separator;
        if (!output.getPath().startsWith(root) || !output.getParentFile().isDirectory()
                || !volume.isDirectory() || output.exists())
            throw new IllegalArgumentException("Unused external build output required");
        Object device = Files.getAttribute(volume.toPath(), "unix:dev");
        if (device.equals(Files.getAttribute(volume.getParentFile().toPath(), "unix:dev"))
                || !device.equals(Files.getAttribute(output.getParentFile().toPath(), "unix:dev")))
            throw new IllegalArgumentException("External volume must be mounted; no internal fallback");
        DexBuilder builder = new DexBuilder(new Opcodes(23));
        if (!new SmaliBuilder(23).buildFile(new File(args[0]), builder))
            throw new IllegalStateException("Single-class assembly failed");
        FileDataStore store = new FileDataStore(output);
        try { builder.writeTo(store); } finally { store.raf.close(); }
    }
}
