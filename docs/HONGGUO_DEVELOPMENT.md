# 红果短剧·开发版

独立于已搁置的 CarPlay。开发包 rocks.aston.hongguotv.mpv.mars 与官方 rocks.aston.hongguotv.mpv 并存；不卸载原版，不清除账号、收藏、记录或设置。

## 基线与源码

- 官方 MPV 0.2.184 / code134，Android6/API23、ARMv7。
- [官方源码 v0.2.184](https://github.com/aston314/hongguo-tv/tree/v0.2.184)：cf20ca6f32c88108ada1e1588e53ec704b0604b1。
- 官方 APK SHA256：b0a66c626617c7d214e762ff2f1f097a83df39ea83358f1e273764a5b8b4b5ec。
- 开发候选0.2.184-mars-dev2，Go UI源提交79ec3340b9c19dd32d78a68cc30b609fce67e11d。版本和自有UI摘要记录在 dependencies.hongguo.json。
- 开发证书 SHA256：1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953。与作者签名不同，不冒充正式发行包。

## 播放与实验边界

MiTV4-ANSM0 的自动解码、非软件恢复、实验关闭会话使用配套 MediaCodec 原生 Surface 与 NDK 调用。保持原片源、编码尺寸、画质和实际倍速，不降低它们来验收。

只调整子 SurfaceView 的 contain 尺寸；使用原比例修正后的逻辑宽高，不改外层 bounds，不调用 setFixedSize，不猜未知尺寸。GPU 路径恢复 MATCH_PARENT。

原生初始化、早期媒体错误或输出超时可最多一次通过原 stop fence 同源转回 GPU，保留位置、暂停、倍速、用户模式及软件恢复状态。不改质量、URL或音频参数；仍失败则显示错误，不循环重试。

**帧混合实验默认关闭，本机性能验收未通过，建议关闭。** 它不是AI/MEMC运动补帧。开启切回GPU，在原画质和2倍速下用户报告明显卡顿；保留实验选择但不宣称补帧已完成。切换通过同源handoff，关闭恢复四项原MPV参数及原生输出。设置状态用只读通知更新，不增加播放期轮询。

## 原版发布检测与后续升级

开发版保留作者 MPV 正式发布清单的启动每日检查、手动检查、网络回退、信任校验和不打扰播放的提示仲裁。官方身份与真实开发身份分别验证；按锁定版本和SHA比较，更高版本及同版本安装包替换均可通知。更高Android要求也保留为发布信息并说明兼容性待评估。失败或只有缓存时不宣称最新。

**只提示版本和作者说明，不下载安装或覆盖开发版。用户收到提示后再安排AI升级。** 每次维护须：

1. 现场核验官方稳定tag、源码、APK、API/ABI、签名和摘要。
2. 三方比较旧官方、当前适配、新官方；检查作者已包含的修复，只保留仍需要的适配。
3. 保留账号数据和恢复包，按同源、原画质和原倍速验收播放、比例、遥控、暂停、切集、后台、实验开关和更新检测。
4. 更新基线锁和回执后再部署；源结构变化时生成器失败关闭，不猜锚点。
5. 原版满足本机相同功能与验收要求后，再由用户决定切回正式版、停止适配。确认账号和记录保留/同步前，不删除开发版。

## 可复现构建

只公开自有源码、最小接线和测试；第三方源码从作者tag获取。APK、原生库、解包目录、账号和设备日志不上传公开Git。

1. tools/prepare_hongguo_source.py 接入自有UI；tools/build_hongguo_preview_core.py 构建匹配自定义版本的API23 ARMv7 PIE。
2. 核对官方清单、APK摘要/签名/API/ABI，在外盘独立 preview-apk 解码。tools/hongguo_preview_package.py 准备独立身份、中文名称、版本及原assets。
3. tools/hongguo_dev_diagnostics.py 只启用开发版本机ADB的WebView调试并保持独立URI，不改全局网络或调试。
4. 顺序运行 patch_hongguo_smoothing.py、patch_hongguo_playback_transport.py、patch_hongguo_official_updates.py；compile_hongguo_smoothing.py 编译三个自有Java类，排除MPVLib替身与测试类。
5. Apktool构建；sign_hongguo_candidate.py 用唯一输出、现场版本核验、证书及全部载荷检查签名。退出0不等于成功，usage、旧DEX、缺失载荷均拒绝。
6. 核对实际包名、名称、API/ABI、版本和CoreVersion；对精确APK做API23隔离守卫，再install -r，核对设备字节、UID和运行态。

过程缓存、DEX和APK使用实际挂载的外盘，缺盘失败，不回退内置。源码、Git和唯一记录留内置。稳定源不可达不能签发最新版结论。

## 验收边界

控制器84项、播放策略/比例7314项、原版检测266项、UI24项及生成器/签名测试，分别覆盖各自边界，不替代最终电视验收。

实际API23类及原队列测试覆盖同源/暂停/倍速/软件恢复、早期错误和过期回调。原始EOF类的同一隔离反例失败，修复后通过。更新检测隔离未来数据不写入应用，不联网或下载安装。

正常应用同源对照与用户实屏反馈支持原生播放明显改善。硬件通道不更新普通SurfaceFlinger缓冲统计，**不宣称已测得60FPS**。早期外部固定片段未经过完整呈现合同，不作正常观看证据。

最终包已完成实际播放、PIP/全屏、暂停/快速切换、即时及跨轮询seek切换、自然切集、后台按原合同暂停/手动恢复、进程重开和联网更新检测。原编码尺寸及1080P偏好、实际2倍速保留。真实竖屏编码1080×1920已在正常应用链路确认，子Surface608×1080与contain计算一致，原1080P偏好和实际2倍速保留。无截图或录像；结束时实验关闭。

当前安装包 SHA256：dcc9c0efd43b3e2e7a35782eba82915cbd2f3c8b4286857c63c6946afae19a26。签名、实际字节、UID与运行态分别核验；不宣称所有格式、所有长期场景完美。
