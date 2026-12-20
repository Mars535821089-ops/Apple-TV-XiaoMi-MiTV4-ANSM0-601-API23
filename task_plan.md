# 小米电视 CarPlay 全方位适配计划

> **CarPlay adaptation is shelved at the user's request (2026-11-01). Do not resume development, device testing or deployment without a new user request. This is not a completed compatibility release.**
> See [current delivery status](docs/DELIVERY_STATUS.md) for the separate desktop, Hongguo and ADB results.


目标：MiTV4-ANSM0 / Android 6.0.1 / API23 的完整电视体验适配、逐项验收与可重复部署源码交付。保留电视系统、原授权、用户数据、Wi-Fi、电脑代理与路由。

## 当前事实

- audit11为已确认可出声的回退基线；中文、16:9主画面、Aerial桌面及一次真实重启后的自动进入桌面已确认。当前实机候选见progress.md，不将实验版本混同已通过的基线。
- 用户已确认电视有声音；音质、杂音、音频打断恢复仍未验收。
- audit11 将四方向映射成原生旋钮顺序。用户明确拒绝上下横移；该版本四向导航判定失败，不能作为最终交付。
- Siri、跨应用全部按钮、长期稳定性仍未完成。
- ADB重启后持续开启与保留已授权电脑：用户要求最后验收，不能提前算通过。

## 阶段

1. [complete] 本地源码已集中；可复现构建重现设备相同APK；型号与安装回执保护、资源保留及公开边界已验证。
2. [in_progress] 找到真实四向导航方案，消除按钮遗漏、错误横移与误触。
3. [pending] 按 docs/ACCEPTANCE.md 完成当前手机可见应用和所有相关按键的逐项实测。
4. [pending] 完成播放/切歌/音量/导航提示/语音/打断恢复/杂音回归。
5. [pending] 完成断连恢复、待机唤醒、资源与长期稳定性验收。
6. [in_progress] 公开 GitHub 源码仓库已创建并推送；构建与部署说明已提供，后续修复继续同步，最终部署仍待回归。
7. [pending] 最后验证 ADB 持续开启、重启后不拒绝既有电脑，再复核全部交付。

## 约束

- 不使用光标；四向必须符合可见界面的空间方向，顺序遍历不能冒充四向导航。
- 只用普通预览窗口，不全屏、不保存截图或录像文件。遥控模拟在电视端执行。
- 不发起真实电话、发送消息或购买，不代为接受手机端法律协议。
- 发布自有适配代码、必要补丁及构建说明；第三方原始APK、解包代码、原生库和设备日志仅留 local/，不进入公开仓库。
- 不改测试到期时间或认证逻辑；不为修复而弱化系统保护。
- 遇到阻塞继续独立工作；只有完整范围实测通过才能标记完成。

## 错误与恢复记录

| 问题 | 已确认结果 | 下一步 |
|---|---|---|
| 绝对轴输入跳过同组控件 | 30ms满幅轴也可从设置首项跳到末项 | 研究原生四向事件，不继续调幅猜测 |
| 四向都改成旋钮步进 | 按钮可遍历，但上下可能横移，用户判定失败 | 拒绝作为最终方案 |
| 交互PCM限制 | 撤回；audit11恢复原厂11项能力后用户确认有声 | 保持当前音频基线，实测杂音和恢复 |
| ADB握手无回应 | 电视在线，用户重开ADB后恢复 | 用户要求最终验证持久开启 |
| 预览AVC编码器初始化失败 | 重启后出现错误0xfffffff4，存在多预览实例；单实例仍失败 | 显式指定AVC编码器名称已恢复普通实时窗口，软件VP8未采用 |
| macOS侧边缩略图 | 不能看清控件，不算界面验收 | 普通窗口恢复后观察，不抢占全屏 |
| 音频实验capabilities不符合预期 | 发现条件记录是type103，type102另有独立记录 | 仿真通过但实机无音频通道；已撤回并恢复audit11 |

## Current verified continuation

Default source remains audit38-render-generation. Last installed/byte-verified live candidate is audit44-ashmem-cleanup, SHA2563234fbf577f9ecef4bb74f5e1868195df4ce09844d117d1f5dd87c56d668361b. It adds ENOSYS-only anonymous mirrored-memory compatibility while preserving all original audio capabilities. Actual patched APK initializer and original destructor passed isolated TV execution; full telephony/Siri and live session acceptance remain open.

Grid/list spatial navigation has partial successful endpoints, but latency, intermittent stale frames, long-press, scrolling and pagination remain failed or unverified. The first-poll-wait and delta-only wheel experiments did not resolve initial freezes and are omitted from audit44. Do not promote partial tests into whole-device acceptance.

Hongguo MPV0.2.136 installed and opened per the user's separate request. Continue original adaptation. Audio experience and final persistent-ADB acceptance remain last. Overall estimated58%; authoritative latest evidence is in progress.md and docs/ACCEPTANCE.md.

## Delivery closeout update

User confirmed ADB reboot acceptance completed on 2026-11-01. CarPlay remains shelved, active goal cleared. Current work is project rename and source synchronization only.

## 2026-11-28 separately authorized Hongguo maintenance

Official185 source changes migrated into the existing developer identity; installed0.2.185-mars-dev1 with matching device bytes and original data identity. Source, build, final signedAPK API23 guards and live playback/update-watcher checks passed. Details and limits: docs/HONGGUO_DEVELOPMENT.md and progress.md. This maintenance does not resume the historical CarPlay stages or mark broader application updates complete. Frame blending remains performance-failed and OFF; native playback retains original quality and speed.

## 2026-12-14 developer Hongguo maintenance

Scope: only developer Hongguo0.2.188-mars-dev1; Aerial and other apps excluded by the user's latest request.

- [complete] Official188 source/APK/signature/API23 and existing developer baseline verified.
- [complete] Playback adaptation migrated, rebuilt, signed and tested; full188 Core/UI retained.
- [complete] Data-preserving developer update, installed bytes/runtime identity and actual playback/history/EOF/update-watcher checks verified.
- [complete] Owned source/provenance and publication checks prepared; verify remote SHA against local HEAD before closing delivery.

Weights for this upgrade: migration60%, installation/acceptance/source40%. Upgrade acceptance and source delivery are complete subject to the final remote-SHA gate recorded by the delivery receipt. This does not resume CarPlay or claim broader app upgrades complete.

## 2026-12-19 Hongguo developer 0.2.191

Scope remains developer Hongguo only.

- [complete] Official0.2.191/source/API23/signature and tool versions verified.
- [complete] Adapted full Core/UI built; Go suite and owned Python58/UI24/Java84+7314+266 checks passed.
- [complete] Candidate signed, certificate and payload verified: SHA25616191bf26af7852543d9efb118f77799e60e520a57118b48a9635a7cb189a389.
- [complete] Sync the version lock, source reference and acceptance documentation to GitHub. Remote commit:3ba70116c5aeb0d4f769756d5156a3b65d4ebc09.
- [complete] Install over the existing developer package, retain its UID/data, and verify 191 on TV. Device bytes, UID, first-install record and CoreVersion match.
- [complete] Finish live playback and official notice acceptance on the TV; native output, preferences and fresh official191 notice status verified.

Weights: migration60%, install/acceptance/source40%, with source synchronization assigned10% of the total. Upgrade verified at100%; television installation and live acceptance are complete. Aerial and other apps remain outside this request.

## 2026-12-20 播放空响应修复

- [complete] 从电视记录定位《布衣枭雄第四季》第205集，并确认当前官方配置在Mac可解析该集媒体。
- [complete] 当前签名播放配置在HTTP200空模型后刷新匿名身份并重试一次；增加对应回归，完整Go Core/播放配置测试通过。
- [complete] 构建签名dev2并覆盖安装；安装APK字节、原UID、首次安装时间和数据目录核对一致。
- [complete] 同一集通过电视1080P播放信息接口，完整媒体下载/解密、Range读取及HEVC/AAC解码通过。
- [pending] 在电视播放器内确认该集实际呈现画面和声音；HTTP媒体链路不能替代此项实屏验收。
