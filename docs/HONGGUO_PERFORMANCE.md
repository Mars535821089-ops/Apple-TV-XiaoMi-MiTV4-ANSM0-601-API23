# dev10 输出掉帧对照

当前应用仍为0.2.192-mars-dev10，未因本轮诊断修改播放配置。总体估算仍86%。

## 实机输入与结果

新增自有工具`tools/probe_hongguo_compositor.js`在本地开发WebView内等待完整预加载完成，核对同一播放会话、编码尺寸、原生Surface尺寸与可见性、硬解及实际2倍速。高清实验在同一缓存文件内重复跳到5秒，稳定2秒后各采样5秒；实际观测媒体窗口有少于1秒的偏差，因此是相近重叠片段，而非逐帧完全相同的区间。工具临时改变叠层可见性，结束后恢复完整界面、原位置及原fetch。等待上限120秒和执行上限25秒分别计时，取消后不再启动后续阶段。

| 样本 | 正常界面前段 | 叠层隐藏 | 正常界面后段 | 可证明范围 |
|---|---:|---:|---:|---|
| 1280×720，同文件连续区段 | 4 | 3 | 0 | 区段不同，不能单独归因于叠层 |
| 1920×1080，HEVC/30fps，相近重叠区段 | 14 | 19 | 22 | 隐藏叠层没有降低本样本的软件输出掉帧计数 |

表中数值均为约5秒内的MPV `frame-drop-count` 增量。高清有效样本的编码尺寸与Surface均保持1920×1080；各段实际播放位置分别约6.567–16.933、7.200–17.367、7.433–16.767秒，实际倍速标志均为2。不能把这些计数转换为物理屏幕帧率，也不能据此完全排除界面计算或宣称全部卡顿已定位。

第二轮高清实验因工具原先把等待与采样共用总时限而缺少第三段，保留为不完整样本，不计入效果结论；后续无合适输入的等待超时也不是应用故障。有效高清样本在历史中的另一剧目取得。完成后原剧目恢复正常播放，测试剧目的第52集完成标记保留，原1080P偏好、NDK硬解、AudioTrack、实际2倍速及关闭的平滑实验均核对通过。无截图、录像或额外媒体文件。

私有证据在已核验外盘`startup-order-192.p66CpW`：`compositor-probe-1.json`、`compositor-probe-2.json`、`compositor-probe-6.json`及`compositor-restoration.json`。源码可公开，设备记录不推送。

## 原生组件核对

- 当前二进制版本为mpv0.36.0-549-g78d43740f5-dirty；media-kit v1.1.11的[依赖声明](https://github.com/media-kit/libmpv-android-video-build/blob/v1.1.11/buildscripts/include/depinfo.sh)固定mpv提交78d43740f52db817d98bcf24fb30a76ab6fa13ff及FFmpeg6.0。
- 对应的[原生Surface输出驱动](https://github.com/mpv-player/mpv/blob/78d43740f52db817d98bcf24fb30a76ab6fa13ff/video/out/vo_mediacodec_embed.c)立即释放待显示缓冲，control返回VO_NOTIMPL。本机诊断没有估计显示帧率反馈；不能用强填60Hz代替实测。
- 对应的[FFmpeg6.0解码器选项](https://github.com/FFmpeg/FFmpeg/blob/n6.0/libavcodec/mediacodecdec.c)包含`ndk_codec`，当前应用明确请求1；本机原生包装在创建播放器时注册Java VM。双后端对照仍需实机验证，不能只凭可配置就宣称性能改善。
- 当前库未确认`vd-queue-enable`；FFmpeg6.0的该解码器没有`operating_rate`选项，二进制中也未找到它。不能把未支持的参数当作已经生效的性能修复。

下一步优先做保持同一媒体、分辨率、倍速、原生Surface及audio/vo计数语义的原生后端对照。若改变同步模式，必须同时检查其他节奏计数，不能以计数口径变化宣称掉帧消失。本轮未实施新的解码后端或时钟调整。

## dev11 受控后端入口（验收中）

自有生成器新增`requestNativeCodecProbe(diagnostic_id, javaBackend)`：请求只排入现有主线程Runnable，核对当前会话、原生模式、播放器所有权及输出就绪后，通过原同源停止栅栏重新建立解码器。原文件、质量、速度、暂停意图保留；默认仍NDK1，JNI0仅为当前视频的临时数据标记，不写偏好，普通下一集不继承。未提供任意MPV属性写入接口，未更改audio同步或vo掉帧策略。

44项相关Python生成约束检查通过，原Go源码仍22fa281；dev11仅更改版本标识及Android实验入口。新工具`probe_hongguo_codec.js`要求完整本地文件、真实高清、同源完整界面及2倍速，逐段核对请求后端、音频、Surface和计数语义，结束明确恢复NDK1及原进度。遇到恢复失败须报告并由正常应用流程恢复，不把回退GPU的数据当成同类成功。候选已构建，尚未取得API23实机和性能通过证据。

### dev11 实机结果

候选已在API23电视安装并校验回读SHA256：de08e2b91c25d450bf1ed30f294adf46a182edb7b2cd961bd27eaf77d73ecae2，实际Go为dev11-22fa281。默认NDK1、原生Surface、实际2倍速和规则revision3正常；空／过期会话请求没有切换或重新加载。

同一完整本地文件、1920×1080 HEVC/30fps、完整界面及2倍速，NDK→JNI→NDK三段约5秒，软件VO掉帧增量分别65、86、49。各段都核对audio同步与vo掉帧策略，源文件一致；输入为相近重叠片段。JNI没有改善，不改变默认后端。工具完成后明确恢复NDK1与原位置，未出现播放错误。此结果不与上一轮另一文件的14/19/22直接比较。

电视只读配置实际声明Amlogic HEVC/AVC解码器，1080P性能配置记录HEVC148fps／AVC149fps；它们是厂商配置，不是本次实际吞吐量。源30fps状态也不是硬件能力上限。两种后端均未取得可靠解码器名称，不据此猜测选择了软件解码器。

额外发现只读Amlogic驱动计数。对照公开[video.c](https://github.com/khadas/linux/blob/1bd6972cd0093725c0b1dc87f6546648bbb22452/drivers/amlogic/amports/video.c)，`frame_rate`读取会重置计算窗口，`frame_count`还包含重复／多帧处理，不能把VF.fps当作物理屏幕独立帧率。`new_frame_count`与`video_drop_vf_cnt`仍需匹配本机固件语义；当前原始样本不构成物理FPS验收。未改写任何驱动参数。

私有证据：`codec-backend-192.6Z4lsw/probe-complete.json`、`owner-guard.json`、`default-runtime.json`、解码器XML及硬件原始计数。后端对照未修复掉帧；后续应研究输出时序并保留独立指标，不用关闭计数或改变统计口径冒充改善。整体仍86%。
