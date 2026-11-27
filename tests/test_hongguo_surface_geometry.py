"""Source-generation contracts only; no decoded APK/device is edited here."""
import importlib.util
from pathlib import Path
import re
import unittest

spec = importlib.util.spec_from_file_location(
    "hongguo_surface_geometry", Path(__file__).resolve().parents[1] / "tools/hongguo_surface_geometry.py")
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)
B, S = geometry.BRIDGE, geometry.SESSION
CALL = f"    invoke-direct {{p0, p1}}, {geometry.ASPECT}"
# This intentionally small, owned fixture reproduces the actual bridge's two
# invoke anchors. Progress is in $3 and calls this shared accessor under its
# original outputReady guard; event callbacks also use the accessor.
FIXTURE = f""".class public final {B}
.super Ljava/lang/Object;
.method static synthetic access$600({B}{S})V
    .locals 0
{CALL}
    return-void
.end method
.method private rendered({S})V
    .locals 5
    invoke-direct {{p0, p1}}, {B}->current({S})Z
    move-result v0
    if-eqz v0, :original_done
    iget-object v1, p1, {S}->output:Lrocks/aston/hongguotv/MpvOutputState;
    const/4 v2, 0x1
    invoke-virtual {{v1, v2}}, Lrocks/aston/hongguotv/MpvOutputState;->ready(Z)Z
    move-result v1
    if-eqz v1, :original_done
{CALL}
    :original_done
    return-void
.end method
.method public surfaceChanged(Landroid/view/SurfaceHolder;III)V
    .locals 0
    return-void
.end method
"""


class SurfaceGeometrySourceTest(unittest.TestCase):
    def setUp(self):
        self.patched = geometry.patch_geometry(FIXTURE)
        self.method = self.patched[self.patched.index(f".method private {geometry.NAME}"):]

    def test_exact_hooks_and_existing_guards_preserved(self):
        self.assertEqual(self.patched.count(geometry.HOOK), 2)
        self.assertEqual(self.patched.count(CALL), 2)
        prefix = self.patched[:self.patched.index(f".method private {geometry.NAME}")]
        self.assertEqual(prefix.replace("\n\n" + geometry.HOOK, "").rstrip(), FIXTURE.rstrip())
        self.assertEqual(self.patched.count(CALL + "\n\n" + geometry.HOOK), 2)

    def test_repeated_missing_and_ambiguous_anchors_fail_closed(self):
        bad = [self.patched, FIXTURE.replace(CALL, "", 1),
               FIXTURE + FIXTURE, FIXTURE.replace("access$600", "aspectAccessor"),
               FIXTURE.replace("{p0, p1}", "{p0, v0}", 1),
               FIXTURE.replace(".method private rendered", ".method public rendered")]
        accessor = FIXTURE[FIXTURE.index(".method static"):FIXTURE.index(".method private")]
        bad.extend([FIXTURE + accessor, FIXTURE + accessor.replace("access$600", "access$601")])
        for source in bad:
            with self.subTest(source=source[:120]), self.assertRaises(ValueError):
                geometry.patch_geometry(source)

    def test_owner_and_epoch_rechecked_after_queries_before_write(self):
        guard = geometry._live_guard()
        self.assertEqual(self.method.count(guard), 2)
        for fragment in ("->current(", "->background:Z", "->destroyed:Z", "->stopFence:",
                         "->isActive()Z", "->playerSurfaceAttached:Z", "->surfaceEpoch:J",
                         f"p1, {S}->player:", f"p0, {B}->player:"):
            self.assertIn(fragment, guard)
        self.assertLess(self.method.index('"dheight"'), self.method.rindex(guard))
        self.assertLess(self.method.rindex(guard), self.method.index("->setLayoutParams("))

    def test_native_requires_loaded_logical_dims_and_holder_bounds(self):
        native = self.method[self.method.index("\n    :mars_geometry_native\n"):]
        self.assertLess(native.index("->loaded:Z"), native.index('"dwidth"'))
        for dimension in ('"dwidth"', '"dheight"'):
            query = native.index(dimension)
            self.assertIn("if-eqz v6, :mars_geometry_done", native[query:query + 350])
        self.assertIn("Landroid/widget/FrameLayout;->getWidth()I", native)
        self.assertIn("Landroid/widget/FrameLayout;->getHeight()I", native)
        self.assertIn("invoke-static {v4, v3, v5, v6}", native)
        self.assertIn("->contain(IIII)[I", native)
        self.assertIn("const/16 v5, 0x11", native)
        self.assertNotIn("getSurfaceFrame", self.method)

    def test_gpu_restores_default_layout_and_unknown_vo_skips(self):
        gpu = self.method[self.method.index('const-string v3, "gpu"'):self.method.index("\n    :mars_geometry_native\n")]
        self.assertIn("if-eqz v3, :mars_geometry_done", gpu)
        for register in ("v3", "v4", "v5"):
            self.assertIn(f"const/4 {register}, -0x1", gpu)
        self.assertNotIn("->loaded:Z", gpu)
        self.assertIn('"current-vo"', self.method)
        self.assertIn('"mediacodec_embed"', self.method)

    def test_identical_dimensions_gravity_and_all_margins_skip_layout(self):
        comparison = self.method[self.method.index("\n    :mars_geometry_compare\n"):self.method.index("\n    :mars_geometry_write\n")]
        for field in ("width", "height", "gravity", "leftMargin", "topMargin", "rightMargin", "bottomMargin"):
            self.assertIn(f"->{field}:I", comparison)
        for side in ("Start", "End"):
            self.assertIn(f"->getMargin{side}()I", comparison)
            self.assertIn(f"->setMargin{side}(I)V", self.method)
        self.assertRegex(comparison, r"(?m)^\s*goto(?:/16|/32)? :mars_geometry_done$")
        self.assertEqual(self.method.count("->setLayoutParams("), 1)
        self.assertIn("invoke-virtual {v1, v2}, Landroid/view/SurfaceView;->setLayoutParams", self.method)
        self.assertIn("->setMargins(IIII)V", self.method)

    def test_no_playback_source_quality_or_outer_holder_writes(self):
        for forbidden in ("setFixedSize", "getSurfaceFrame", "->command(", "->setProperty", "->setOption",
                          "loadfile", "screenshot", "Bitmap", "frame-drop", "scale=", "fps=", "iput"):
            # Commentary about old MPV values may mention loadfile; code must not.
            instructions = "\n".join(line for line in self.method.splitlines() if not line.strip().startswith("#"))
            self.assertNotIn(forbidden, instructions)
        self.assertIn(".catch Ljava/lang/RuntimeException;", self.method)
        self.assertIn(".catch Ljava/lang/LinkageError;", self.method)

    def test_registers_and_invoke_35c_word_limits(self):
        self.assertIn(".locals 12", self.method)  # p0=v12, p1=v13
        for register in re.findall(r"\b[vp]\d+\b", self.method):
            absolute = int(register[1:]) + (12 if register[0] == "p" else 0)
            self.assertLess(absolute, 16)
        for operands in re.findall(r"invoke-\w+ \{([^}]*)\}", self.method):
            self.assertLessEqual(len(operands.split(",")), 5)


if __name__ == "__main__":
    unittest.main()
