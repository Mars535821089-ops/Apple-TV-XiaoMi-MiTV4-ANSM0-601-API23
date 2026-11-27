# 红果短剧·开发版

此功能独立于已搁置的 CarPlay 适配。开发版与原官方红果使用不同包名，原版的账号、记录与设置保留。开发版不是发布者的正式安装包。

## 基线与功能

- 官方 MPV 基线：0.2.184 / versionCode134，最低 Android6/API23。
- 官方源码：`aston314/hongguo-tv`，tag `v0.2.184`，提交 `cf20ca6f32c88108ada1e1588e53ec704b0604b1`。
- 官方 APK SHA256：`b0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec`。
- 开发版包名：`rocks.aston.hongguotv.mpv.mars`，名称“红果短剧·开发版”，仅打包本机所需 ARMv7。
- 实验功能是 MPV 的帧混合平滑，不是 AI/MEMC 运动补偿，也不把屏幕刷新率或配置值冒充实际视频帧率。
- 默认关闭。开启时记录原有 `video-sync`、`interpolation`、`tscale` 与 `override-display-fps`；关闭时恢复原值。显示同步使用 Android 实际报告的刷新率，不硬编码60，也不把显示率冒充视频帧率。偏好已保存与播放器恢复完成分别呈现；恢复失败不会显示为成功。
- 清晰度、倍速、音量、音频补偿和解码选择不由该开关修改。原 MPV 原生库与播放封装原样保留。

设置页末尾的“开发版实验”区域提供开关。它沿用原应用的设置导航分组，使用遥控器左右键选择操作、确定键切换。播放器无法确认实际生效时会保留未知状态。

## 源码与构建

本仓库提供自有 Java 控制器、UI 模块、编译与最小 Smali 接线工具。第三方完整源码从[发布者仓库](https://github.com/aston314/hongguo-tv/tree/v0.2.184)取得；官方 APK 从[对应发布页](https://github.com/aston314/hongguo-tv-releases/releases/tag/v0.2.184)取得。二进制 APK、反编译目录、设备日志和账号资料不上传到公开仓库。

1. 在项目 `local/` 下建立独立源码克隆，切至上述官方提交。保留官方 `update-mpv.json`，先验证安装包大小、SHA256、签名、API 与 ARMv7。
2. `tools/prepare_hongguo_source.py` 把自有 UI 接入独立克隆并建立本地提交。不得直接修改正在使用的第三方工作目录。
3. `tools/build_hongguo_preview_core.py` 使用该提交构建 API23 ARMv7 PIE。自定义版本必须与发布者版本前缀一致；CoreVersion 同时标记本地源提交。
4. 用 Apktool 解码官方 APK 到外盘下名为 `preview-apk` 的独立目录。`tools/hongguo_preview_package.py --base-manifest ...` 验证官方来源并准备独立包名、名称与源码身份，恢复全部原始 assets。
5. `tools/hongguo_dev_diagnostics.py` 仅为开发版启用经授权本机 ADB 可访问的 WebView 调试，并保持独立 URI 的生成与解析一致。工具不更改电视全局调试或网络设置。
6. `tools/patch_hongguo_smoothing.py` 添加默认关闭的偏好接口与主线程所有权保护。`tools/compile_hongguo_smoothing.py` 把自有 Java 控制器转成 API23 DEX，编译用 MPVLib 替身不得进入安装包。
7. 用 Apktool 构建、单独开发签名并检查实际 APK 的包名、名称、最低 API、ABI、CoreVersion、原生播放库与 assets。原版和开发版签名不同，不能相互覆盖。
8. 先在暂存 APK 上运行 `tests/hongguo/device/SmoothGuardProbe.java` 的 API23 独立守护检查，再以 `install -r` 更新同包名开发版，验证实际安装字节。

工具链、下载缓存、DEX、解码与构建产物使用已挂载外盘。源码、Git 与不可重建记录留在项目；缺盘明确失败，不回退内置盘。构建前重新核对发布者稳定版本，有新版时先迁移再验证。

Core构建和独立包准备入口均调用 `tools/hongguo_freshness.py`，现场核对官方稳定清单的版本、版本码、大小、摘要及平台要求；来源不可达或基线变化时停止，不用旧缓存宣称最新。工具链的官方稳定发布核对仍需在构建和发布前完成。

## 验证边界

`python3 tests/run_hongguo_smooth_java.py` 验证控制器默认、读回、恢复及失败重试；`node --test tests/hongguo/smooth-motion-ui.test.cjs` 验证开关、异步状态、旧回调和重建。它们不替代电视实播。

实机对照需固定剧集、清晰度、倍速与会话，比较掉帧增量及音画差值，检查暂停、切集和关闭恢复。不会保存截图或录像。实验结束后保持开关关闭，是否日常启用由用户决定。

### 2026-11-27 实机结果

在 API23 电视安装的候选 SHA256 为 `ddadc7adb31dedf48b2e9f81ecc336147100cb1d4ee6cc4b7cc7046b7232687c`；独立 API23 守护探针11项、Java边界84项、UI20项通过。原 MPV 库和 assets 保留。上游 Go 测试及本仓库27项 Python 回归通过；这些测试分别覆盖各自边界，不代表完整视觉验收。

| 对照 | 开启 | 关闭 | 边界 |
|---|---|---|---|
| 同一720P/30fps播放会话，1倍速，各约6秒 | 显示同步为真，掉帧增加2，末次音画差约15ms | 原参数恢复，掉帧增加0，末次音画差小于1ms | 连续不同片段的短窗口，不能据此证明主观画质收益 |
| 同一会话，2倍速，各约6秒 | 显示同步为真，掉帧增加106，末次音画差约14ms | 掉帧增加115，末次音画差小于1ms | 两种状态均明显掉帧，未证明实验能改善倍速流畅度 |

实际显示报告60.000004Hz用于同步提示，输出估计值波动且插值帧计数不可用，不能宣称60fps补帧成功。[对应 MPV 文档](https://github.com/mpv-player/mpv/blob/78d43740f52db817d98bcf24fb30a76ab6fa13ff/DOCS/man/options.rst)说明，显示同步依赖输出条件，速度调整后的帧率接近显示率时也可能不进行插值。

遥控键路径可从设置向下到“检查更新”，再向右经过许可入口到实验开关，确定键开启、再次确定关闭。该功能不修改上游的其他导航规则。关闭确认与恢复失败状态均保留。已知小项：设置操作可能引发两次有界状态读取；没有新增播放期轮询，不影响开关默认关闭，但尚未合并这两次请求。

官方版更新到包含修复的版本后，可直接回到原“红果短剧”使用原有登录；开发版只承载额外试验。试验设置及开发签名不迁入官方版。
