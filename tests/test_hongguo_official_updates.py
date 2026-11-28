"""Offline owned fixtures for updater transformation; no device or vendor fixture."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('official_updates', Path(__file__).resolve().parents[1] / 'tools/patch_hongguo_official_updates.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)
O, M = mod.OWNER, mod.MANIFEST
SHA = 'b0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec'
BASE = dict(schema=1, variant='mpv', version_name='0.2.184', version_code=134, sha256=SHA, package_name='rocks.aston.hongguotv.mpv')


def block(signature, text='', access='private'):
    return '.method '+access+' '+signature+'\n'+text+'\n.end method\n'


def fixture():
    # Purpose-built structural stand-ins, not copied implementation bodies.
    gate = lambda r, s: f'''    const-string {r}, "available"
    iget-object {s}, p0, {O}->state:Ljava/lang/String;
    invoke-virtual {{{r}, {s}}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result {r}'''
    updater = '.class final '+O+'\n.super Ljava/lang/Object;\n'
    updater += block('publish()V', '''    .locals 4
    const-string v3, "0.2.184-mars-dev2"
    invoke-virtual {v1}, Lorg/json/JSONObject;->toString()Ljava/lang/String;''')
    updater += block('lambda$checkNow$2$rocks-aston-hongguotv-AppUpdater(ILrocks/aston/hongguotv/AppUpdater$Manifest;Ljava/lang/String;)V', f'''    .locals 1
    const-string p1, "error"
    iput-object p1, p0, {O}->state:Ljava/lang/String;
    return-void
    :accepted
    iput-object p2, p0, {O}->latest:{M}''', 'synthetic')
    updater += block('checkNow(Z)V', '''    .locals 3
    # network scheduling marker
    const-string v1, "waiting_permission"
    const-string v1, "waiting_installer"''')
    updater += block('maybePrompt()V', gate('v0', 'v1')+f'''
    invoke-direct {{p0}}, {O}->canShow()Z
    iget-object v0, p0, {O}->preferences:Landroid/content/SharedPreferences;
    const-string v1, "dismissed_code"
    if-lt v0, v1, :cond_1
    goto :goto_0
    :cond_1
    # host allowPrompt marker
    :goto_0
    return-void''')
    updater += block('lambda$maybePrompt$7$rocks-aston-hongguotv-AppUpdater(Lrocks/aston/hongguotv/AppUpdater$Manifest;Z)V', gate('p2', 'v1')+'\n'+ '\n'.join('    const-string v1, '+mod.quoted(s) for s in ('发现新版本 ', '红果短剧有新版本可以安装。', '\n\n覆盖升级保留账号和记录。', '立即更新'))+'\n    # keep notes and host/canShow arbitration', 'synthetic')
    updater += block('lambda$maybePrompt$5$rocks-aston-hongguotv-AppUpdater(Lrocks/aston/hongguotv/AppUpdater$Manifest;Landroid/content/DialogInterface;I)V', f'    .locals 0\n    invoke-direct {{p0, p1}}, {O}->beginDownload({M})V', 'synthetic')
    for sig in ('defer('+M+')V', 'beginDownload('+M+')V', 'launchInstaller('+M+')V', 'showInstallRecovery('+M+'Ljava/lang/String;)V', 'cleanupCache()V', 'resume()V', 'handleInstallResult(Landroid/content/Intent;)V'):
        updater += block(sig, '    .locals 0\n    # obsolete install/cache path\n    return-void')
    updater += block('readManifest(Ljava/lang/String;I)Ljava/lang/String;', '    # existing public network/mirror/timeouts preserved')
    updater += block('start()V', '    # daily automaticCheckDue schedule preserved')
    manifest = '.class final '+M+'\n'+block('<init>(Lorg/json/JSONObject;Ljava/lang/String;)V', f'''    .locals 12
    const-string v11, "0.2.184-mars-dev2"
    invoke-static {{v9, p1, v1, v4}}, Lrocks/aston/hongguotv/UpdatePolicy;->validateVariant(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;I)V
    move-object v9, p2
    invoke-static/range {{v1 .. v11}}, Lrocks/aston/hongguotv/UpdatePolicy;->{mod.SIGNATURE}''', 'constructor')
    return updater, manifest


class WatcherTests(unittest.TestCase):
    def test_exact_owner_change_preserves_actual_identity_and_variant(self):
        source, manifest = fixture()
        output, changed = mod.transform(source, manifest, BASE)
        self.assertEqual(changed.replace(mod.POLICY, 'Lrocks/aston/hongguotv/UpdatePolicy;'), manifest)
        self.assertIn('"0.2.184-mars-dev2"', output)
        self.assertIn('move-object v9, p2', changed)

    def test_original_schedule_transport_and_prompt_arbitration_survive(self):
        source, manifest = fixture()
        result, _ = mod.transform(source, manifest, BASE)
        for signature in ('start()V', 'readManifest(Ljava/lang/String;I)Ljava/lang/String;'):
            capture = []
            mod.method(source, signature, lambda b: capture.append(b) or b)
            self.assertIn(capture[0], result)
        for marker in ('canShow()Z', '# host allowPrompt marker', '# keep notes and host/canShow arbitration'):
            self.assertIn(marker, result)

    def test_watch_only_no_installer_or_download_entrypoint(self):
        result, _ = mod.transform(*fixture(), BASE)
        for sig in ('beginDownload('+M+')V', 'launchInstaller('+M+')V', 'showInstallRecovery('+M+'Ljava/lang/String;)V', 'resume()V', 'cleanupCache()V'):
            capture = []
            mod.method(result, sig, lambda b: capture.append(b) or b)
            self.assertNotIn('obsolete install/cache', capture[0])
            self.assertNotIn('startActivity', capture[0])
        self.assertNotIn('->beginDownload(', result)
        self.assertIn('"watch_only"', result)
        self.assertIn('"manual_install"', result)
        self.assertIn('"official_check_fresh"', result)

    def test_sha_release_dismissal_and_future_sdk_prompt(self):
        result, _ = mod.transform(*fixture(), BASE)
        self.assertNotIn('"dismissed_code"', result)
        self.assertIn('"mars_official_dismissed_release"', result)
        self.assertEqual(result.count('->releaseKey('), 2)
        self.assertIn('"incompatible"', result)
        self.assertEqual(result.count('->marsPromptState()Z'), 2)
        self.assertIn('->newer(', result)
        self.assertIn(SHA, result)
        self.assertIn(mod.quoted('知道了'), result)
        self.assertNotIn(mod.quoted('立即更新'), result)
        capture = []
        mod.method(result, 'lambda$maybePrompt$7$rocks-aston-hongguotv-AppUpdater(Lrocks/aston/hongguotv/AppUpdater$Manifest;Z)V', lambda b: capture.append(b) or b)
        self.assertIn('iget-object v1, p0, '+O+'->message:Ljava/lang/String;', capture[0])

    def test_fresh_flag_only_on_accepted_network_assignment(self):
        result, _ = mod.transform(*fixture(), BASE)
        self.assertEqual(result.count('iput-boolean p1, p0, '+O+'->marsFreshOfficial:Z'), 1)
        capture = []
        mod.method(result, 'checkNow(Z)V', lambda b: capture.append(b) or b)
        self.assertIn('clearInstallHandoff()V', capture[0])
        self.assertIn('const/4 v0, 0x0', capture[0])
        # Reconciliation is a terminal-success/cache operation, never an error healer.
        capture = []
        mod.method(result, 'marsReconcile()V', lambda b: capture.append(b) or b)
        self.assertNotIn('"error"', capture[0])
        self.assertNotIn('"checking"', capture[0])
        self.assertIn(mod.quoted('（缓存的原版发布信息，尚未完成本次联网核验）'), result)

    def test_missing_ambiguous_and_already_applied_fail_closed(self):
        source, manifest = fixture()
        for altered in (source.replace('publish()V', 'renamed()V'), source+block('publish()V'), source.replace('"dismissed_code"', '"unknown"'), source.replace('"available"', '"other"')):
            with self.assertRaises(ValueError):
                mod.transform(altered, manifest, BASE)
        output, changed = mod.transform(source, manifest, BASE)
        with self.assertRaises(ValueError): mod.transform(output, changed, BASE)
        with self.assertRaises(ValueError): mod.transform(source, manifest.replace('validateVariant(', 'missingVariant('), BASE)

    def test_wrong_identity_and_baseline_fail_closed(self):
        source, manifest = fixture()
        with self.assertRaises(ValueError): mod.transform(source.replace('-mars-dev2', ''), manifest, BASE)
        for field, value in (('schema', 2), ('schema', True), ('variant', 'standard'), ('version_name', '0.02.185'), ('version_name', '1.2'), ('sha256', 'x'*64), ('sha256', '0'*63), ('package_name', mod.DEV_PACKAGE), ('version_code', 0), ('version_code', True), ('version_code', 2**31)):
            with self.assertRaises(ValueError): mod.transform(source, manifest, dict(BASE, **{field: value}))

    def test_next_official_baseline_needs_no_generator_edit(self):
        source, manifest = fixture()
        next_base = dict(BASE, version_name='0.2.185', version_code=135, sha256='a'*64)
        source = source.replace('0.2.184-mars-dev2', '0.2.185-mars-dev3')
        manifest = manifest.replace('0.2.184-mars-dev2', '0.2.185-mars-dev3')
        result, changed = mod.transform(source, manifest, next_base)
        self.assertIn('"0.2.185-mars-dev3"', result)
        self.assertIn('"0.2.185"', result)
        self.assertIn('"'+'a'*64+'"', result)
        self.assertNotIn('0.2.184', result)
        self.assertIn('"0.2.185-mars-dev3"', changed)
        with self.assertRaises(ValueError):
            mod.transform(*fixture(), next_base)
        with self.assertRaises(ValueError):
            mod.transform(source, manifest.replace('dev3', 'dev4'), next_base)

    def test_cached_non_newer_never_claims_current(self):
        result, _ = mod.transform(*fixture(), BASE)
        capture = []
        mod.method(result, 'marsReconcile()V', lambda b: capture.append(b) or b)
        reconcile = capture[0]
        cached = reconcile.split('    :current\n', 1)[1].split('    :current_fresh\n', 1)[0]
        self.assertIn('->marsFreshOfficial:Z', cached)
        self.assertIn('if-nez v2, :current_fresh', cached)
        self.assertIn('const-string v1, "idle"', cached)
        self.assertNotIn('const-string v1, "current"', cached)
        self.assertIn(mod.quoted('上次记录的原版发布 '), cached)
        self.assertNotIn(mod.quoted('原版暂无新发布；开发版基于 0.2.184，保留当前开发版。'), cached)
        fresh = reconcile.split('    :current_fresh\n', 1)[1].split('    :message_ready\n', 1)[0]
        self.assertIn('const-string v1, "current"', fresh)
        self.assertIn(mod.quoted('原版暂无新发布；开发版基于 0.2.184，保留当前开发版。'), fresh)

    def test_internal_or_absent_volume_rejected_without_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'AndroidManifest.xml'
            target.write_text('<manifest package="'+mod.DEV_PACKAGE+'"/>')
            with patch.object(mod.os.path, 'ismount', return_value=False), self.assertRaises(ValueError):
                mod.prepare(root, root/'nonexistent-lock')
            self.assertEqual(target.read_text(), '<manifest package="'+mod.DEV_PACKAGE+'"/>')
        # TMPDIR is intentionally external during builds; it cannot stand in
        # for an internal path. Use the existing source directory, without writes.
        internal = Path(__file__).resolve().parent
        with patch.object(mod.os.path, 'ismount', return_value=True), self.assertRaises(ValueError):
            mod.prepare(internal, internal/'nonexistent-lock')


if __name__ == '__main__':
    unittest.main()
