#!/usr/bin/env python3
"""Prepare the isolated developer APK's existing updater as an official-release watcher.

Only two AppUpdater smali files change; upstream transport, schedule and bridge
trust remain intact. This generator contains no vendored source or network I/O.
"""
import argparse
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

OWNER = 'Lrocks/aston/hongguotv/AppUpdater;'
MANIFEST = 'Lrocks/aston/hongguotv/AppUpdater$Manifest;'
POLICY = 'Lrocks/aston/hongguotv/MarsOfficialUpdatePolicy;'
DEV_PACKAGE = 'rocks.aston.hongguotv.mpv.mars'
SIGNATURE = 'validate(Ljava/lang/String;ILjava/lang/String;IJLjava/lang/String;Ljava/lang/String;Ljava/lang/String;ILjava/lang/String;)V'
RELATIVE = Path('smali_classes3/rocks/aston/hongguotv')


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Missing or ambiguous anchor: ' + old[:110])
    return source.replace(old, new, 1)


def method(source, signature, change):
    pattern = re.compile(r'(?ms)^\.method [^\n]*' + re.escape(signature) + r'\n.*?^\.end method')
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise ValueError('Missing or ambiguous method: ' + signature)
    m = matches[0]
    return source[:m.start()] + change(m.group()) + source[m.end():]


def body(source, signature, replacement):
    def replace(old):
        return old.splitlines()[0] + '\n' + replacement.strip() + '\n.end method'
    return method(source, signature, replace)


def quoted(value):
    return json.dumps(value, ensure_ascii=True)


def helpers(version, sha):
    # New private methods only: registers stay <= 15 and all calls <= 5 words.
    return f'''
.method private marsHasNewOfficial()Z
    .locals 4
    iget-object v0, p0, {OWNER}->latest:{MANIFEST}
    if-eqz v0, :none
    iget-object v1, v0, {MANIFEST}->name:Ljava/lang/String;
    iget-object v0, v0, {MANIFEST}->sha256:Ljava/lang/String;
    const-string v2, {quoted(version)}
    const-string v3, {quoted(sha)}
    invoke-static {{v1, v0, v2, v3}}, {POLICY}->newer(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Z
    move-result v0
    return v0
    :none
    const/4 v0, 0x0
    return v0
.end method

.method private marsPromptState()Z
    .locals 2
    const-string v0, "available"
    iget-object v1, p0, {OWNER}->state:Ljava/lang/String;
    invoke-virtual {{v0, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    if-nez v0, :yes
    const-string v0, "incompatible"
    invoke-virtual {{v0, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    if-eqz v0, :no
    :yes
    invoke-direct {{p0}}, {OWNER}->marsHasNewOfficial()Z
    move-result v0
    return v0
    :no
    const/4 v0, 0x0
    return v0
.end method

.method private marsDismissed()Z
    .locals 3
    iget-object v0, p0, {OWNER}->preferences:Landroid/content/SharedPreferences;
    const-string v1, "mars_official_dismissed_release"
    const-string v2, ""
    invoke-interface {{v0, v1, v2}}, Landroid/content/SharedPreferences;->getString(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v0
    iget-object v1, p0, {OWNER}->latest:{MANIFEST}
    iget-object v2, v1, {MANIFEST}->sha256:Ljava/lang/String;
    iget-object v1, v1, {MANIFEST}->name:Ljava/lang/String;
    invoke-static {{v1, v2}}, {POLICY}->releaseKey(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-virtual {{v0, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v0
    return v0
.end method

.method private marsReconcile()V
    .locals 4
    iget-object v0, p0, {OWNER}->state:Ljava/lang/String;
'''+''.join(f'''    const-string v1, "{state}"
    invoke-virtual {{v1, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :reconcile
''' for state in ('current', 'available', 'ready', 'incompatible', 'idle'))+f'''    return-void
    :reconcile
    iget-object v0, p0, {OWNER}->latest:{MANIFEST}
    if-nez v0, :known
    const-string v0, "idle"
    iput-object v0, p0, {OWNER}->state:Ljava/lang/String;
    const-string v0, {quoted('尚未取得原版发布信息；开发版基于 '+version+'，请检查更新')}
    iput-object v0, p0, {OWNER}->message:Ljava/lang/String;
    return-void
    :known
    invoke-direct {{p0}}, {OWNER}->marsHasNewOfficial()Z
    move-result v1
    if-eqz v1, :current
    const-string v1, "available"
    iget v2, v0, {MANIFEST}->minSdk:I
    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I
    if-le v2, v3, :state_ready
    const-string v1, "incompatible"
    :state_ready
    iput-object v1, p0, {OWNER}->state:Ljava/lang/String;
    new-instance v1, Ljava/lang/StringBuilder;
    const-string v2, {quoted('原版有新发布 ')}
    invoke-direct {{v1, v2}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    iget-object v2, v0, {MANIFEST}->name:Ljava/lang/String;
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const-string v2, {quoted('；开发版基于 '+version+'。请让维护者适配升级，保留当前开发版。')}
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    iget v2, v0, {MANIFEST}->minSdk:I
    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I
    if-le v2, v3, :message_ready
    const-string v2, {quoted(' 原版要求更高版本的 Android，当前电视不兼容；仍需维护者评估适配。')}
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    goto :message_ready
    :current
    iget-boolean v2, p0, {OWNER}->marsFreshOfficial:Z
    if-nez v2, :current_fresh
    const-string v1, "idle"
    iput-object v1, p0, {OWNER}->state:Ljava/lang/String;
    new-instance v1, Ljava/lang/StringBuilder;
    const-string v2, {quoted('上次记录的原版发布 ')}
    invoke-direct {{v1, v2}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    iget-object v2, v0, {MANIFEST}->name:Ljava/lang/String;
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    const-string v2, {quoted('；开发版基于 '+version+'。本次尚未联网确认，请检查更新，保留当前开发版。')}
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    goto :message_ready
    :current_fresh
    const-string v1, "current"
    iput-object v1, p0, {OWNER}->state:Ljava/lang/String;
    new-instance v1, Ljava/lang/StringBuilder;
    const-string v2, {quoted('原版暂无新发布；开发版基于 '+version+'，保留当前开发版。')}
    invoke-direct {{v1, v2}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    :message_ready
    iget-boolean v2, p0, {OWNER}->marsFreshOfficial:Z
    if-nez v2, :fresh
    const-string v2, {quoted('（缓存的原版发布信息，尚未完成本次联网核验）')}
    invoke-virtual {{v1, v2}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    :fresh
    invoke-virtual {{v1}}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1
    iput-object v1, p0, {OWNER}->message:Ljava/lang/String;
    return-void
.end method

.method private marsSnapshot(Lorg/json/JSONObject;)V
    .locals 2
    const/4 v1, 0x1
    const-string v0, "watch_only"
    invoke-virtual {{p1, v0, v1}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    const-string v0, "manual_install"
    invoke-virtual {{p1, v0, v1}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    const-string v0, "upstream_base_version"
    const-string v1, {quoted(version)}
    invoke-virtual {{p1, v0, v1}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    const-string v0, "upstream_base_sha256"
    const-string v1, {quoted(sha)}
    invoke-virtual {{p1, v0, v1}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;
    const-string v0, "official_check_fresh"
    iget-boolean v1, p0, {OWNER}->marsFreshOfficial:Z
    invoke-virtual {{p1, v0, v1}}, Lorg/json/JSONObject;->put(Ljava/lang/String;Z)Lorg/json/JSONObject;
    return-void
.end method
'''


def transform(updater, manifest, baseline):
    if 'marsHasNewOfficial' in updater or POLICY in manifest:
        raise ValueError('Already prepared; use a fresh decoded candidate')
    version, sha = baseline['version_name'], baseline['sha256']
    code = baseline['version_code']
    canonical = r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)'
    if (type(baseline.get('schema')) is not int or baseline['schema'] != 1
            or baseline.get('variant') != 'mpv'
            or baseline.get('package_name') != 'rocks.aston.hongguotv.mpv'
            or not isinstance(version, str) or re.fullmatch(canonical, version) is None
            or type(code) is not int or not 0 < code <= 0x7fffffff
            or not isinstance(sha, str) or re.fullmatch(r'[a-fA-F0-9]{64}', sha) is None):
        raise ValueError('Invalid pinned official MPV baseline')
    sha = sha.lower()
    if 'validateVariant(' not in manifest:
        raise ValueError('Missing original variant validation')
    manifest = once(manifest, 'Lrocks/aston/hongguotv/UpdatePolicy;->' + SIGNATURE, POLICY + '->' + SIGNATURE)
    # Fail closed on the actual development identity; never replace it by official.
    identities = []
    pattern = r'"' + re.escape(version) + r'-mars-dev[0-9]+"'
    for text in (updater, manifest):
        names = set(re.findall(pattern, text))
        if len(names) != 1:
            raise ValueError('Missing or ambiguous actual developer version identity')
        identities.append(names.pop())
    if identities[0] != identities[1]:
        raise ValueError('Developer version identities disagree')
    first = updater.index('.method ')
    updater = updater[:first] + '.field private marsFreshOfficial:Z\n\n' + updater[first:]
    updater = method(updater, 'publish()V', lambda b: once(once(b, '    .locals 4', '    .locals 4\n\n    invoke-direct {p0}, '+OWNER+'->marsReconcile()V'), '    invoke-virtual {v1}, Lorg/json/JSONObject;->toString()Ljava/lang/String;', '    invoke-direct {p0, v1}, '+OWNER+'->marsSnapshot(Lorg/json/JSONObject;)V\n\n    invoke-virtual {v1}, Lorg/json/JSONObject;->toString()Ljava/lang/String;'))
    completion = 'lambda$checkNow$2$rocks-aston-hongguotv-AppUpdater(ILrocks/aston/hongguotv/AppUpdater$Manifest;Ljava/lang/String;)V'
    updater = method(updater, completion, lambda b: once(b, f'    iput-object p2, p0, {OWNER}->latest:{MANIFEST}', f'    iput-object p2, p0, {OWNER}->latest:{MANIFEST}\n\n    const/4 p1, 0x1\n    iput-boolean p1, p0, {OWNER}->marsFreshOfficial:Z'))
    updater = method(updater, 'checkNow(Z)V', lambda b: once(b, '    .locals 3', '    .locals 3\n\n    invoke-direct {p0}, '+OWNER+'->clearInstallHandoff()V\n    const/4 v0, 0x0\n    iput-boolean v0, p0, '+OWNER+'->marsFreshOfficial:Z'))
    # Preserve prompt host arbitration and all lifecycle checks in the original methods.
    def prompt_gate(b, register):
        pattern = r'    const-string '+register+r', "available"\s+iget-object (\w+), p0, '+re.escape(OWNER)+r'->state:Ljava/lang/String;\s+invoke-virtual \{'+register+r', \1\}, Ljava/lang/String;->equals\(Ljava/lang/Object;\)Z\s+move-result '+register
        matches = list(re.finditer(pattern, b))
        if len(matches) != 1: raise ValueError('Prompt state gate changed')
        return re.sub(pattern, '    invoke-direct {p0}, '+OWNER+'->marsPromptState()Z\n    move-result '+register, b)
    def prompt(b):
        b = prompt_gate(b, 'v0')
        start = b.index('    iget-object v0, p0, '+OWNER+'->preferences:')
        end = b.index('    :cond_1', start)
        old = b[start:end]
        if '"dismissed_code"' not in old or 'if-lt v0, v1, :cond_1' not in old: raise ValueError('Dismissal anchor changed')
        return b[:start] + f'    invoke-direct {{p0}}, {OWNER}->marsDismissed()Z\n    move-result v0\n    if-eqz v0, :cond_1\n    goto :goto_0\n\n' + b[end:]
    updater = method(updater, 'maybePrompt()V', prompt)
    def dialog(b):
        b = prompt_gate(b, 'p2')
        for old, new in [('发现新版本 ', '原版有新发布 '), ('红果短剧有新版本可以安装。', '原版有新发布。'), ('立即更新', '知道了')]:
            b = once(b, quoted(old), quoted(new))
        # Use the reconciled notice itself so cached releases and future SDK
        # incompatibility are explicit in the TV dialog as well as its snapshot.
        suffix = '    const-string v1, ' + quoted('\n\n覆盖升级保留账号和记录。')
        b = once(b, suffix, '    const-string v1, '+quoted('\n\n')+'\n    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n'+f'    iget-object v1, p0, {OWNER}->message:Ljava/lang/String;')
        return b
    updater = method(updater, 'lambda$maybePrompt$7$rocks-aston-hongguotv-AppUpdater(Lrocks/aston/hongguotv/AppUpdater$Manifest;Z)V', dialog)
    updater = method(updater, 'lambda$maybePrompt$5$rocks-aston-hongguotv-AppUpdater(Lrocks/aston/hongguotv/AppUpdater$Manifest;Landroid/content/DialogInterface;I)V', lambda b: once(b, '->beginDownload(', '->defer('))
    updater = body(updater, 'defer(Lrocks/aston/hongguotv/AppUpdater$Manifest;)V', f'''    .locals 3
    iget-object v0, p1, {MANIFEST}->name:Ljava/lang/String;
    iget-object v1, p1, {MANIFEST}->sha256:Ljava/lang/String;
    invoke-static {{v0, v1}}, {POLICY}->releaseKey(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    move-result-object v2
    iget-object v0, p0, {OWNER}->preferences:Landroid/content/SharedPreferences;
    invoke-interface {{v0}}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    const-string v1, "mars_official_dismissed_release"
    invoke-interface {{v0, v1, v2}}, Landroid/content/SharedPreferences$Editor;->putString(Ljava/lang/String;Ljava/lang/String;)Landroid/content/SharedPreferences$Editor;
    move-result-object v0
    invoke-interface {{v0}}, Landroid/content/SharedPreferences$Editor;->apply()V
    return-void''')
    for sig in ['beginDownload('+MANIFEST+')V', 'launchInstaller('+MANIFEST+')V', 'showInstallRecovery('+MANIFEST+'Ljava/lang/String;)V', 'handleInstallResult(Landroid/content/Intent;)V']:
        updater = body(updater, sig, f'    .locals 0\n    invoke-direct {{p0}}, {OWNER}->publish()V\n    return-void')
    updater = body(updater, 'cleanupCache()V', f'    .locals 1\n    const/4 v0, 0x1\n    iput-boolean v0, p0, {OWNER}->cacheCheckComplete:Z\n    return-void')
    updater = body(updater, 'resume()V', f'''    .locals 1
    iget-boolean v0, p0, {OWNER}->destroyed:Z
    if-nez v0, :done
    invoke-direct {{p0}}, {OWNER}->publish()V
    invoke-direct {{p0}}, {OWNER}->maybePrompt()V
    :done
    return-void''')
    return updater + '\n' + helpers(version, sha), manifest


def prepare(decoded, lock):
    decoded = decoded.resolve(strict=True)
    volume = Path('/Volumes/Mars-私人服务器')
    if not os.path.ismount(volume) or volume not in decoded.parents or decoded.stat().st_dev != volume.stat().st_dev:
        raise ValueError('Decoded candidate must reside on the mounted external volume')
    if ET.parse(decoded / 'AndroidManifest.xml').getroot().get('package') != DEV_PACKAGE:
        raise ValueError('Only the isolated developer package may be patched')
    baseline = json.loads(lock.read_text())['official_mpv']
    paths = [decoded / RELATIVE / name for name in ('AppUpdater.smali', 'AppUpdater$Manifest.smali')]
    originals = [p.read_text() for p in paths]
    changed = transform(*originals, baseline)  # Validate every anchor before any writes.
    for path, source in zip(paths, changed):
        path.write_text(source)
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('decoded', type=Path)
    parser.add_argument('--lock', type=Path, default=Path(__file__).resolve().parents[1] / 'dependencies.hongguo.json')
    args = parser.parse_args()
    try:
        prepare(args.decoded, args.lock)
    except (ValueError, OSError, KeyError, ET.ParseError) as error:
        raise SystemExit(str(error))
    print('Official MPV release watcher prepared; automatic download/install disabled')


if __name__ == '__main__':
    main()
