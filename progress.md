# 执行记录

## 2026-10-31

- 用户将范围明确为全方位适配，并要求本地源码集中、公开GitHub仓库、方便重部署。
- 现有结果只作为分项证据：声音输出与开机Aerial已确认，四向导航明确失败。
- 已建立完整计划与研究结论。进度按全方位验收重新估为50%，不再沿用局部任务的90%。
- 公开仓库准备中；没有宣称仓库已经创建。
- ADB持久开启与重启后原电脑授权保留，安排为最终验收项。
- 所有既有本地运行材料已移动到 local/runtime/，旧工作路径改为指向该目录的符号链接；未复制大体积工具或删除用户资料。
- 已提取9个自有适配类与5个原厂类的388行钩子补丁。原厂完整解包源码和二进制不进入公开仓库。
- 从干净原厂基线重建audit11，签名APK SHA256与设备安装版完全一致；原始资源与资产568项保留，ARM32对齐32例、桥接30例、HID分配复制4例通过。
- 构建环境发现系统python3为3.9、与pyelftools要求不符；已固定uv使用现有Python3.12.4，哈希读取改为兼容的分块实现。构建和6项边界测试已通过。
- 单实例预览显式指定 OMX.amlogic.video.encoder.avc 后，普通800×450窗口再次获得当前CarPlay画面；默认按类型创建AVC编码器曾初始化失败。
- 公开仓库已创建并推送： https://github.com/Mars535821089-ops/Apple-TV-XiaoMi-MiTV4-ANSM0-601-API23 。默认分支 codex/tv-carplay-adaptation，初始提交2ef6a23；GitHub REST确认公开。
- 用户新增实机失败：iPhone画面、电视声音的视频播放明显不同步。保持该项失败，研究MainHighAudio102缓冲协商；不能把此前“出声”确认升级为音频全通过。
- 定位原厂CFLString常量头，原先只按裸字符串定位无法发现属性引用的问题已修正；找到audioLatencies、audioLatencyMs、mainBuffered等引用点。
- 低延迟媒体协商实验候选已生成并通过原厂函数仿真：100媒体AAC-LC，省略102/103媒体能力；其他交互/语音格式保留。签名候选SHA256 887397bab38683d17424d7cce4ed100ef7b5e1401949b5ac6a5404fdf6149695。此为待验收候选，不进入默认构建，不宣称降低延迟。
- 媒体实验覆盖安装进行中；保留已知可出声audit11用于必要时覆盖回退。
- 媒体实验安装已通过设备字节核对，PID9900无线画面建立；QQ音乐播放页显示暂停图标和前进进度，但电视CarCast没有播放AudioTrack，日志也无媒体音频SETUP。实验判定失败，已启动audit11覆盖回退。
- 安装客户端等待电视单次确认时超过180秒，但设备端随后实际完成安装；已依据设备字节结果确认，不因客户端超时重复安装候选。部署工具需要补充超时后的状态核对与独立verify-install能力。
- audit11覆盖回退已返回Success，设备安装包MD5与8a21cc7d签名基线再次一致，接收服务启动后无线会话已恢复。未把75ms屏幕流参数当作音频延迟证据。
- Aerial官方MIT源码来源已确认；v1.72发布资产SHA256与电视安装包完全一致，源码提交为b8e12bcf0175c8e8f6ede546d92210ff8ce5841f。上游已有v1.73，但不升级当前电视。

- 安装超时状态核对回归先复现失败后修复；新增verify-install只读核对入口。14项测试通过。
- Aerial1.72官方源码已以固定提交子模块纳入；后续clone需带--recurse-submodules。
- 恢复基线后播放媒体，实机MainHighAudio102请求audioLatencyMs=1000；确认仍走原厂AAC-LC通道，继续研究接收端延迟，尚未宣称同步修复。

- media_queue_probe签名SHA256 7c319a474f61cfaa1315a165d1b2e657f4b8d2c7cd34db49066835b41ab88203 已覆盖安装并核对字节，数据和配对保留；遥控选择原配对手机后无线画面与AAC-LC音轨建立。8项队列换算仿真通过；没有实际手机声画同步确认。
- Consumer Menu独立方向诊断候选构建完成，SHA256 c3b78145b59decfc7bf5ef82322c9cd6f6aa14c8498167e9aa4bcabe2d5b8583，原资源568项保留，分配复制4例通过；准备实测，默认构建继续保持audit11。

- Consumer Menu候选已核对安装包字节并恢复无线会话，媒体音轨建立，音频已回到原缓冲设置；独立Right/Down及原wheel对照均未出现预期焦点变化。该候选判定失败，准备恢复audit11。默认版本在新增诊断开关后再次构建，SHA256仍为8a21cc7d，16项边界测试通过。

- Consumer Menu额外对照：Home按钮可以回到应用网格，网格中的独立Right仍不动；不是全部HID都失效。此前仪表板一次wheel无响应不能推断整体描述被拒绝。已启动audit11覆盖回退，保留数据与原配对。

- 回退安装客户端超过等待时限后，电视确认窗口进入无响应；ADB身份、getprop、shell与dumpsys仍可用，InputDispatcher显示android系统窗口保留超过120秒的未处理按键队列，非CarCast窗口队列。核验仍是Consumer Menu候选。普通遥控、普通预览按键和点击均未完成确认，未重复发起安装。已执行电视故障恢复重启，后续再核对安装状态；不是ADB最终持久验收。
- 历史交付目录已物理集中到local/legacy-delivery，原路径改为兼容符号链接；修正旧状态文件中“还未出声”的过时结论，保留旧文本供追溯。

- 故障恢复重启命令已结束，但尚未观察到新的boot_id；设备调试TCP可达而ADB离线，新握手关闭且无有效头。不能宣称电视已重启。已请用户方便时进行物理断电恢复；源码工作继续。
- 部署工具增加回归：安装命令不因固定180秒期限主动关闭等待电视确认的通道；先复现该限制测试失败，再修改，16项测试通过。旧客户端或外部中断后的verify-install仍保留，不重复安装未知状态。该流程改动尚待设备恢复后的实机回归。

- 后续目标轮已重新核验：ADB仍offline，未取得新boot_id；用户物理恢复请求仍待回应。没有重发安装或重启。
- 完成保留原字段的additive-menu隔离诊断候选，SHA256 1fc244a58b3d50785d2e0629286b329430a8291de76059905a8a9e3bfe745192，构建回执build/outputs/additive-menu-probe.json。原资源568项保留、签名v1/v2/v3通过，字段检查与4例ASLR分配复制通过，19项边界测试通过。未安装到电视，默认版本不采用该方案。
- 恢复后顺序：先核对实际APK并完成audit11回退、验证无线与输入基线；再决定是否安装additive-menu进行F2..F5诊断。只有手机接受且符合空间方向后才能调整实体遥控器映射，随后逐应用验收。

- 用户确认已断电再通电后，新boot_id已核对为df676007-4490-4651-9e8f-36f652bdb698，sys.boot_completed=1，原电脑授权ADB恢复；未手动启动桌面时Aerial前台。原失败候选仍在，随后audit11覆盖安装返回成功并核对SHA256一致，数据保留。此恢复不作为最终ADB持久验收。

- 用户已静置遥控器，并安排先独立完成声音与ADB以外的兼容修复；声音和ADB留待最后配合验收。
- 发现并隔离复现：onPause之后CnHold长按任务和CnInput排队报告继续发送。实际输入类及onPause运行在电视独立进程，原生传输使用隔离计数替身，不向手机发送输入；修复前hold/queue两项均FAIL。
- 已增加onPause、窗口失焦及会话结束的取消钩子，清除重复任务、排队按键、待释放语音状态；中立报告在主线程排队释放，避免在原生结束回调内直接调用传输。修复后hold/queue均PASS，宿主19项测试通过。测试初次因隔离Activity缺少Application而异常，已修正夹具；该异常发生在测试进程，不是CarCast进程崩溃。
- audit12-input-lifecycle签名SHA256 719838c527568133f16775531954175fc988e2d954eced60dea15b11613ed157，原资源568项保留；正在保留数据覆盖安装，待真实应用回归。

- audit12-input-lifecycle已完成覆盖安装，设备安装包与719838c5候选字节一致。普通预览出现旧帧滞留，停止并重开唯一预览客户端后恢复当前接收首页；不以旧帧作为验收证据。

- 软件预览恢复当前画面后，安装版audit12完成约1.2秒方向长按，设备记录600ms起、约250ms间隔重复，释放后无新增非中立报告，网格焦点停止。首次“长按中回主页”调度实际先于长按，不计该复合场景通过；改用观察到按下后再触发主页的顺序避免时序误判。

- 第二次复合测试通过设备事件观察保证Right按下在前、Home在后、Right释放在最后。安装版26518于12:52:03开始重复，12:52:06失焦后只发中立报告，后续超过20秒无非中立注入，前台核对Aerial。该场景通过；不把预览瞬间的旧帧作为应用身份依据。
- 启动audit13-additive-menu覆盖安装；该候选包含audit12输入清理修复及保留原字段的方向诊断，SHA256 b86626124a763b98e7aac6c9eec4387df515de16f6da0beb997b57526fec90e7。实体方向键暂沿用旋钮映射，仅F2至F5发送诊断方向。

- audit13附加Consumer Menu候选实机未通过：原wheel可逐项从音乐到LEXUS，F2/3/4/5报告分别输出buttons16/32/64/128，但音乐位置的左、右、下，以及LEXUS位置的上未产生正确方向移动。先前瞬间落点不能排除预览旧帧，不作为有效输入证据。保留原字段仍无效，后续仅验证一次标准Generic Desktop D-pad字段，停止继续猜Consumer数值。
- Aerial屏保预览黑背景仅为观察：源码采用SurfaceView独立图层，设备日志出现AVC解码器工作，无当前匹配播放错误证据；不能据此称实体屏保黑屏，未改变画质或播放设置。

- audit14-additive-dpad构建与分配复制通过，SHA256 c8d14474fdda374440003f9cc274be0eb5130206ae389641c53f388cbcdcbbc8，原资源568项保留；开始覆盖安装作一次标准D-pad对照。不是默认构建，也不将宿主验证当作方向兼容通过。

- audit14 Generic Desktop D-pad实机未通过：右方向未移动，普通wheel三步可从电话到信息；在信息图标处D-pad下未进入同列设置，D-pad左未到地图，仍停在信息。已启动保留数据回退audit12。向上正向对照期间普通预览获取连续两次超时，不将该未观察场景算通过或失败；现有左右下反例已足以拒绝该方案。

- audit14回退在设备身份核验阶段因ADB离线退出，未发出重复安装；当前最后已核对安装版仍是audit14，不能称为已回退。
- 原有小米6095局域网服务可探活，Home接口返回status0，但未恢复ADB；Aerial8790管理接口需要已有随机凭据，未绕过保护。随后通过原有power接口作一次待机唤醒检查，首个请求status0，第二个请求超时；不能据此确认已唤醒，未重复发送状态不明的电源切换。现有邻居缓存和设备基线未找到可验证的唤醒地址，未猜测目标或改变网络配置。
- 删除默认源码中的未使用旧光标handle/click及Activity的cnCursor/cnX/cnY字段，保留configure与已验证输入修复。新默认audit15-no-legacy-cursor构建成功，SHA256 eb941e07a0037dc84fcf0939f9eafc0ce294676897b81a1720608175bd92fbef，DEX中旧光标字段与提示均已消失。尚未安装；audit12原回退包继续保留。19项测试通过。

- 待机唤醒请求超时后，未重复切换电源。定向接口探测未改变网络：既有en0/en1连接分别探测，未找到可验证的TV邻居唤醒地址；精确检索当前会话的既有TV ARP记录同样未找到唯一地址，因此未向猜测MAC发送唤醒。已请用户方便时仅确认亮屏，若黑屏按一次电源，声音及ADB设置不需现在配合。

- 用户确认电视始终亮屏，因此旧power接口status0不代表实际进入待机，待机唤醒验收仍未完成。
- 之后短暂恢复调试并核对另一个新boot_id，开机43秒时Aerial在前台；用户也确认本次开机ADB默认开启。随后再次离线，已发出的audit12保留数据覆盖请求未取得完成结果，不能把“最后核对audit14”写成当前安装版已确定，也不能重复安装。现无存活安装客户端；恢复后先verify-install。
- 旧日志定位到画面监视器在149683ms无新TextureView回调后主动拆断会话，接着触发重连。撤除仅凭画面静默结束会话的规则，保留真实SDK会话结束重连。静态边界回归修复前FAIL、修复后PASS，完整20项测试通过。
- audit16-observe-frame-silence构建完成，SHA256 eecbe2e5ecf97aa5d4a1d26afa2caea3531c4414828739f53cc89f764417debb；568项原资源、581项非DEX原始条目保留，ARM32对齐32例、桥接30例、HID复制4例、v1/v2/v3签名通过。未安装，仍须真实会话验收。空间四向继续保留失败状态，整体进度仍57%。

- 用户重新开启ADB后，短暂读取到新启动及Aerial前台；audit12只读核对明确不匹配，所以此前回退未能确认。随后发起一次audit16覆盖请求，普通预览仅见Aerial，无本次安装确认框。安装过程中调试再次离线；没有字节核对结果，audit16也不能称已安装。专用连接重建仍无响应；已仅停止失联的本机安装客户端，不重复安装，当前设备版本未知。

- 用户进一步确认ADB开机“允许”稍后变“拒绝”，该项明确失败，不把此前默认开启反馈视为持久性通过。恢复后已用桌面现有ConfigReceiver启用keep_adb，回执keep_adb=true、adb_enabled=1；这是保持施工连接，最终重启验收仍最后。
- 只读核对证实此前audit16实际上已安装，SHA256与eecbe2e5回执一致，无须重复安装。新增实际Android交叠方向回归先FAIL；修复CnHold仅匹配当前方向键释放后，hold/queue/overlap三项PASS。排队夹具首次因类加载未产生输入报ERROR，已增加冷启动余量，再运行原实现得到正确overlap FAIL后修复。
- 发现Surface所有权缺陷：原SurfaceView销毁经route(0,null)错误清除活跃TextureView输出。提取实际route、用真实Android Surface与隔离native sink先FAIL后PASS；保留其他slot与真正TextureView销毁的原行为。日志过滤同步保留脱敏surface证据，新增边界先FAIL再PASS，完整21项通过。
- audit18-surface-ownership SHA256 ba390c3c9c39b8c166b32f0390f578a08f3168aabe73ef9583ee07ada3786c51已覆盖安装并核对设备字节。无线会话恢复后frames从111增至564、持续超过150秒更新；这只证明本轮画面有更新，不能把先前所有停帧都归因于已修路由，也不代表长期稳定通过。
- 用户要求再次实测上下：audit18网格电话处按Down实际横移到音乐，按Up横移回电话，报告分别wheel+1/-1。四向仍失败。为排除旧帧对先前原轴观察的干扰，仅用原HID既有X/Y做一次单元/满幅对照，不更换Usage或描述符；audit19-axis-diagnostic已安装核对，SHA256 e4a059f906b958583b31e2f554a4454bd9e145131c52d4e27d25df127a5a99e1。当前测试结果待记录，默认仍audit18。
- 实机Aerial来源发生漂移：发现当前版本1.74/code94、最后更新时间2026-10-31 12:02:33；安装包SHA256 6faea5a357b5036f3d0bab2454df795f433bd54c0a754a7e9d4569648ed2306a与官方v1.74 standard发布资产一致。变化原因未确认；本轮没有执行Aerial升级。为对应现用版本，源码子模块固定到官方v1.74提交3094d55c7ba17818974a4e51cb793e3cf4ddb486，依赖锁保留旧1.72元数据。
- 当前整体估算58%，仅因真实画面更新与输入边界回归推进；空间四向、全部应用、Siri、完整重连、声音、最终ADB仍未完成。

- 19原轴对照已有可靠真实画面证据：网格满幅Y可上下同列，但设置首项驾驶专注模式一按满幅Down直达末项无障碍，单位Up仍不动。再次拒绝原轴作为全应用方案，不继续盲调幅度。
- audit20-reconnect-lifecycle已构建，SHA256 0955f6a6c99b73e1f518bd423e3d21f268f1b6a3628b36e4a49f515101dcc5d5。真实main-screen回调取消旧task、服务销毁取消、run身份保护，实际类和回调在Android隔离VM先FAIL后PASS。21项宿主及3项输入隔离回归保持通过。未单独部署20。
- audit21视频重建诊断包含20修复并已安装核对，SHA256 38addfbbf54ca62a6ce5746d21d667dbd64d9cc9e9b2c35e7daf8ac3e9670c30。F10 Activity.recreate保持PID9215，窗口和TextureView重建；受监控的这一段未出现session disconnected，随后出现新帧。长时仍有停帧/后来自行恢复记录，不能称停帧根因全修，也未将重建自动加入观察器。
- 用户要求继续并指出卡住：后续继续自主推进，不将状态回答作为停止点。原生轴路线不够，启动按现有视频流焦点几何的可否定探针设计；用户已明确全权处理并退出反复问答，按技能例外自主选择实现路线。新设计经独立builder check无关键缺口，结论仅覆盖探针。
- 纯Java几何算法10项人工夹具由空实现FAIL到PASS；异步探针fresh-frame、重复请求、超时、取消及缺帧合同通过，并注入移除guard的变异证明取消回归会FAIL。ECJ3.37.0/R8 8.3.37固定官方来源和SHA256，编译期自有Host桩严格排除设备DEX，不下载整套Android SDK。
- audit23-focus-probe构建完成，SHA256 7070765b389a4a4b7400228b3e79e55d4aa95b2b5677ffbf3283b44399c8bb06，正进行一次保留数据部署，尚未核对完成。仅F2/F3执行一次wheel前后内存取样并输出矩形，无Select、无截图文件、默认实体方向暂不改。不得将探针安装或人工测试当成方向适配通过。

- audit23已安装并核对7070765b候选，API23无类验证崩溃。真实网格F2焦点电话→音乐，F3反向回电话，但两次均输出no stable focus，按失败处理。继续用计数/矩形文本区分取样、帧稳定性和检测阈值，不保存像素或图片。
- audit24-focus-metrics构建通过，SHA256 d67ef0f2b3b94bcb6b015b7c458039fd504af8d5ce594d72cee50fff23caa05a；正发起一次覆盖安装，结果待核对。source当前geometry统计增加changed/best/second/bounds/fill，仅日志数字；所有像素仍临时内存。独立Android重连和Surface回归再次通过。

- audit24已安装核对，真实网格changed=1015但best=0；设置相邻行changed=14828，超过原28%整页门槛，错误被拒绝。增加真实尺寸的大列表行夹具先FAIL后修正45%门槛，人工几何11项通过，整页变化仍拒绝。
- audit25已安装核对，SHA256 6eb25f0dc89a81a598863153f42c7a541670e698b73f8523121b77e825875c40。真实图标候选raw=360像素、bounds57,20,97,74、fill166/1000，说明细边框和标签组合被填充率误排除。新增彩色图标细边框夹具先FAIL，再采用边框覆盖判据后12项通过；audit26构建与覆盖安装核对9288d86b通过，尚未将真实识别算通过。
- 独立代码审查发现Probe.cancel跨线程双读/取帧后发布、取消未撤销CnInput延迟探针报告、几何分析OOM逃逸。已用LOCK/epoch及输入代次标记修正，锁内仅入队、不调用native，启动时拒绝积压或仍按住的按钮。API23真实Input Handler隔离先FAIL后PASS，证实取消探针报告被丢弃且普通用户报告保留；Java取帧中取消、积压、取消代次及OOM合同也先FAIL后PASS。尚在native中的已发送报告无法撤回，不把它称为排队取消保证。
- audit27-probe-cancellation候选构建通过，SHA256 992fd4e9f71a330dfb7f48d589495eafd8c4b8e860c16ae56bf98113c925d65d；正进行一次保留数据覆盖，结果待核对。仍为独立探针，默认20不采用，方向映射未完成。

- audit27已安装核对992fd4e9，独立复核未发现限定范围内新的确定严重取消/死锁/异常逃逸问题。真实图标探针现找到best465、bounds122,20,163,74、edge451/1000，但仍被“必须再来一张不同视频帧”的稳定条件挡住。实际CarPlay新焦点静止后可停止发帧，该条件错误。
- 新增“操作后已有新帧、同一帧重复采样稳定也应完成”的状态回归，旧条件FAIL；改为新帧门槛加150ms矩形稳定后PASS，操作前旧帧仍不能确认。人工几何12项及Probe合同保持通过。audit28-focus-settling构建完成并发起一次保留数据覆盖，设备结果待核对，真实矩形识别尚待这一版复测。

- audit28已覆盖安装并核对1188652d。真实网格F2首个成功输出rect122,20,163,74（音乐），elapsed500ms；随后反向电话rect57,20,97,74（731ms），再向前音乐610ms、地图1319–1444ms、第二行LEXUS/日历/设置也输出对应矩形496–1785ms。仍有部分动作changed=0未确认，不能把整页或方向通过。需继续列表、标签和未确认输入诊断，不能盲补发。
# 2026-10-31 空间执行继续

audit28在设置列表实测：正向38,55,313,83（743ms）、反向38,27,313,55（629/1439ms），一次正向虽实际移动但2200ms未确认，保留超时。网易云播客121,5,148,22、我的93,5,120,22、精选64,5,91,22识别，与普通实时预览一致；不是四向完成。网格存在一次changed=0和跨过高德的路径，必须保留跳项风险。

Ruling: 已有三类控件几何证据，开始有界空间路径候选；先验证纯状态机和旧焦点识别，再接入实体键。用户已全权委托直接执行，不为实现选择再次等待。整体仍58%。


## audit32空间方向首轮实机

已安装核对audit32-spatial-lifecycle，SHA256 a66ae25fc3493fb1d50f855c6f27c18724b4e47d2de3ea6634f7eaac5ced087d，PID21056。真实DPAD_DOWN从电话穿过同排焦点到同列播放中（3518ms）；DPAD_UP回电话（2581ms），普通预览逐终点确认。Right电话到音乐2198ms。之后Down音乐第一步Maps964ms，下一步changed=0超时，实际预览已在信息，安全门禁停止，未盲回滚/Select。方向可靠性与响应速度仍不通过，不能宣称完整四向。新候选真实普通窗口，无图片/录像文件。

审查修正：OOM不能留下永久busy；前向同坐标循环unknown；焦点外页面变化保守检测；音量/失焦stop保持unknown；明确Back/Menu与新的主屏连接cancel重置。API23实际CnKeys+KeyEvent隔离验证门禁/UP释放/音量/Home/方向单路由先红后绿，实际队列取消/用户报告保留通过。

## audit33–37继续：取帧、圆形焦点与显示所有权

audit33摘要排除本次空白取帧：51840不透明像素且亮像素/均值正常。一次会话Texture帧停10，F10重建后同PID恢复，独立停帧尚未统一归因。audit34实机音乐Down到LEXUS正确3559ms、Up回音乐4674ms；连续其他列仍超时。audit35把观察诊断延至7秒仍失败，未当作修复；一次Up在中途PlayingNow后图像摘要7秒不变，随后预览已Messages，继续查显示/观察时序。不得继续盲加等待。

源码查到观察器每100ms重复getBitmap，即使没有新Texture帧；已先红后绿改为只对新版本读回一次，缓存同一新帧用于稳定确认，未实机验证改善。新增圆形按钮闭合环与残缺环拒绝两项几何（共14项），与方框/列表分开，未夸大应用覆盖。

独立确定缺陷：旧CnRender迟到Available可覆盖新实例output，之后旧Destroyed不清理但释放旧纹理。API23真实SurfaceTexture/Surface、实际Available与route、隔离native sink先FAIL后PASS；修复阻止不同活动实例抢输出，current为空时保留重新进入，旧实例不绑定/不安排watch。默认源码audit36已构建47e88f82b736232a2c5fa8b98a1e7b6830339af6245740ac62ca5b71a86c5f91，未单独安装。不把此所有权缺陷宣称为所有停帧根因。

目前安装audit35 d996f5a54591a113ee456082afe67a80ab8232b5535acabdaa042cb210764493 PID23591。audit37（含36所有权及新帧缓存）正在构建。已有自动重连，启动接收器前必须确认会话状态，禁止无脑Down+OK，否则已连接卡会变成断开。监控包含CarCast-screen与OMX组件名，拒绝色彩格式17=软件解码的无证据判断。

## audit38 baseline and audit39 render-generation candidate

Default audit38 built f1a7cc7e6c75bced995e81914effe32a88a15653152b9bde3b6e68becac57e45 (not separately installed). Latest-owner weak reference prevents obsolete A from reclaiming current while B is temporarily destroyed; real API23 SurfaceTexture/Surface regression failed before, passed after, including B re-entry and zero obsolete binds/watch scheduling. Probe cache now checks render generation: repeated frame numbers across replacement cannot confirm old focus, and replacement during baseline capture sends no input. Both new cases failed before and passed after.

Installed audit37 cached fresh-frame candidate still froze at 5 initial frames; F10 restored the same process. Afterwards Music DOWN reached same-column LEXUS in3278ms, bottom-row RIGHT reached Calendar1301ms and Settings924ms. Settings DOWN again timed out after7s: list navigation remains FAILED. Extending observation or reducing repeated GPU reads is not a demonstrated freeze fix. Native in/out count attempts, not checked-success values. Active component is OMX.amlogic.avc.decoder.awesome; color-format17 alone was not evidence. A zero-wait drain-after-input tail-frame window is under investigation; no native decoder patch applied yet. Candidate39 f58fec7a41979a9b4a971809ec8977a72f0962b83201aebe4e7212abace533df install in progress, do not repeat before receipt.

## audit40 live decoder status and audit41 controlled first-poll wait

audit40 installed/verified8d9c64a788fe937f1351a7e4cced345da37d663658081b7124e2013e043d8af8, PID25566. Real settings DOWN/DOWN/UP/UP reached adjacent rows, but timings5324/585/2628/591ms remain poor. Native telemetry recorded648 successful queue and642 successful release returns, no nonzero status in that bounded segment. At21:15:03 DOWN there were4 queue/3 release, no calls04-07, then08 had8 queue/9 release. This supports the tail-frame window but does not prove all freezes share it.

Controlled audit41 built73b300ba63ef119efcbe784b03420bf61f2a197bd710489a050e0b2caa9449a8, not installed yet. It changes only the first output poll of initial drain to5000us at the exact original header boundary; subsequent polls stay0. Actual original Thumb first poll failed the5000 expectation, wrapper passed6 ASLR/status cases with unchanged SP/callee registers/fallback/result/LR. Return telemetry remains enabled for the contrast, defaults unchanged. Await independent read-only review before install.

## Decoder probe source delivery

Return telemetry and first-poll wait are separate opt-in build modes with baseline-label protection. Both were independently reviewed; no definite ABI/stack/tail-branch defect found. Return telemetry12 emulation cases, first-wait6 cases including original-loop secondpoll0 passed. The first-wait hook affects initial drain entry only, including error-drain entry, not every output-loop iteration. It is not an independent asynchronous pump and cannot guarantee outputs completing after5ms.

Controlled audit41 one-time installation now pending; verify receipt before any retry. No live41 performance or reliability acceptance yet. Default38 and no-wait spatial39 remain available. Full project stays incomplete58%, audio/finalADB deferred.

## audit41 first-poll contrast: not accepted

Installed/verified73b300ba63ef119efcbe784b03420bf61f2a197bd710489a050e0b2caa9449a8, PID27280. Initial Home changed dashboard to grid, but DOWN Phone->Music1460ms then next forward observation failed after7s (total8621ms). Native queue/release3311/3300 returns all0 in this captured period. At21:39:49 there were9 queue/10 release, then50-57 no calls;58 had1/1,59 had17/17. Thus the bounded5ms first-poll experiment has NOT established a complete tail-frame/stall fix. Keep it out of defaults. Continue investigating report transport and native frame arrival; do not simply keep raising timeouts or mark spatial navigation complete.

## audit42 delta-only and separate telephony failure

Added light-appearance polarity handling: original geometry selected the old row in a synthetic light UI; now17 geometry fixtures and all probe/path/generation contracts pass. This is not light-theme hardware acceptance. Relative Wheel descriptor is Data/Variable/Relative; known sender copies bytes and visible queues do not deduplicate. Delta-only opt-in removed only its redundant zero report. Actual API23 Host.send/CnInput isolated test failed with2 reports before, passes with1 plus preserved normal cancellation neutral afterward.

audit42 installed/verified8e2b960dbc08298284a69a92164029ef36d465c8b37bfe50f40d8d9a932ee31c, PID28307. Initial Right still timed out (baseline38 frames unchanged), so delta-only is not a demonstrated initial-freeze fix. F10 recreated output, then a separate new MainAudio(100) telephony request negotiated0x40000000/Opus48k at80ms and failed38/0x26; SDK tore down the session. No real phone call was initiated by our tests. This connection-breaking audio-format path is now being traced, preserving media AAC102 and all required user functions. Audio subjective acceptance remains deferred.

## 2026-11-01 actual shared-memory compatibility

Confirmed the original memfd_create syscall385 returns -1/errno38 on the API23 television. The mirror initializer propagates38 before the audio decoder is created. Added an ENOSYS-only fallback using anonymous ashmem with original page/power-of-two alignment and exact double mapping; all audio capability records remain untouched.

Independent review found a cleanup bug when a valid reservation is address0; added a failing ASLR fixture, corrected to an explicit reserved flag, and passed20 actual Thumb/C adapter execution cases. Native TV test of the C adapter passed successful alignment/alias and three mapping failure cleanup cases. More strongly, the EXACT audit44 APK library loaded in an isolated television process, its actual patched initializer created both normal and power-of-two rings; synthetic wrap alias passed and its original vendor destructor released/cleared all six words. No phone calls/audio input were used.

Candidate audit44 SHA2563234fbf577f9ecef4bb74f5e1868195df4ce09844d117d1f5dd87c56d668361b is in one-time installation; verify the pending receipt before retrying. This proves the old-kernel allocation fix, not telephony audio quality, Siri, direction reliability or full session acceptance. Default remains audit38 pending live app evidence.

Hongguo MPV0.2.136 was installed and launched, installed-byte check passed. Real playback, sound and full remote traversal were not accepted; its successful install does not advance CarPlay completion.

## User-directed closeout - 2026-11-01

CarPlay adaptation SHELVED. Goal remains paused, not achieved. No further adaptation tests, code changes or deployment are authorized by this status question. Owned preview/monitor stopped and CarCast force-stopped; Aerial foreground verified again. Aerial1.74 and Hongguo MPV0.2.136 installed. Aerial startup/Home/icon labels were previously confirmed; Hongguo complete playback/remote/audio acceptance, persistent ADB reboot-duration acceptance and full AirPlay/mirroring acceptance remain unverified. See docs/DELIVERY_STATUS.md. Do not describe the entire non-CarPlay scope as fully accepted.

## 2026-11-01 user-confirmed ADB and project rename

User confirmed ADB reboot acceptance is complete. Project renamed to Apple TV-XiaoMi MiTV4-ANSM0-601-API23 locally; GitHub uses Apple-TV-XiaoMi-MiTV4-ANSM0-601-API23 because spaces are normalized to hyphens. CarPlay stays shelved and the user cleared the active goal. No adaptation testing or new reboot is authorized by this rename. Historical technical CarPlay component names are retained for source reproducibility.
# 2026-11-27 Hongguo maintenance (CarPlay remains shelved)

Official MPV0.2.184 installed with original data identity retained. Separate 红果短剧·开发版0.2.184-mars-dev1 installed; API23 installed-byte match verified. Added a default-OFF frame-blending experiment with exact four-option restoration, current-player ownership guards and truthful pending/unavailable states. Actual 1x/2x playback reached display-sync when enabled; native/ADB remote toggle tests passed and experiment was left OFF. The short 720P comparisons did not establish a smoothness improvement; both 2x windows dropped many frames. No MEMC/AI/60fps claim, screenshots or recording.

Verification: Java84 boundary assertions, UI20 tests, Python27 regressions, API23 APK guard11 checks and upstream Go suite passed. Reproducible own source and provenance: `docs/HONGGUO_DEVELOPMENT.md`, `dependencies.hongguo.json`. Build/package entry points now stop if the official stable baseline changes or cannot be verified. All-application updates remain incomplete; CarCast official download could not be verified and Dangbei download did not complete. Subjective frame-blending/ghosting and long-term performance acceptance remain open; overall Hongguo developer delivery95% using the established50/20/20/10 module weights.

# 2026-11-27 Native playback and upstream-release watcher

Developer0.2.184-mars-dev2 installed at exact SHA256dcc9c0efd43b3e2e7a35782eba82915cbd2f3c8b4286857c63c6946afae19a26. Original app/data retained. NativeSurface+NDK preserves source, quality and actual2x; user physically confirmed noticeably smoother picture. Added child contain geometry, one-time same-source GPU transport recovery, five-argument fenced experimental handoff and seek-clock protection shared by progress reporting. Original early-EOF negative control fails, corrected callback passes actualAPI23 queue guards.

Original-author MPV update watching retained with distinct official/developer identities, version/SHA comparison, same-tag replacements, higher-SDK notices and truthful cache/error states. Television live check confirmed official0.2.184; isolated future/replacement inputs never touched app data or network. No automatic download/install; user returns for adapted upgrade.

Frame-blending experimental performance FAILED on target; user reported stutter. Restored SAMEsource/coded1882x1080/actual2x Native, marked visible warning and left OFF. No quality/speed reduction, no AI/MEMC or measured60fps claim.

Final runtime checks: actual media keys, PIP/fullscreen contain, pausedON/OFF withsameposition, rapidtoggle, seek45immediate/15after0.75s/35after1.2s, fresh process preservingquality/rate/default, naturalEOFnextsource, backgroundoriginalpause/manualresume. PureJava84+7314+266, Node24, Python58 and full upstreamGo suite onfinalUI source79ec passed. Final exact signedAPK API23watcher15/transport30 guards passed. Genuineportrait coded/logical1080x1920 and nativechild608x1080 subsequently verified in the normal app, same1080P preference/actual2x retained; no all-format or indefinite stability claim. Public ownsource/scripts/tests/docs only; private logs/accounts/media/APKs remain excluded. BroaderTVapplicationupdates unfinished; CarPlay staysshelved.

# 2026-11-28 Hongguo developer upgrade to 0.2.185

Developer0.2.185-mars-dev1/code135 rebuilt from official source c2b373d3247d2ed04ff199fc09bec56d1e0839f4 plus owned UI source31f5106a27e12c637e9863c592df3881074fc939. Installed signed SHA2562e94063ef9d013711d3d522beab17ff2103fbb864e0cd8335cc6b33f9f9b1cde matches device bytes; original developer UID, first-install identity and preferences retained. Independent official184 app and184 developer recovery artifact retained.

Upstream185 season/resume fixes are included. MPV Java/JNI and native player libraries are unchanged upstream; existing native transport, contain geometry, same-source recovery, seek guard and notice-only official release watching are preserved. R8 updated to official stable9.5.34; signing, tool and officialMPV source freshness verified before release.

Full185 Go suite and owned Python58/Node24/Java84+7314+266 passed. Exact signed APK API23 transport30/watcher15 guards passed. Live185 GoCore identity, original1080P preference/actual2x, nativeSurface/NDK, media pause/resume, paused seek35 then immediate experimentalON/OFF, same-source native restoration, window/fullscreen contain, natural EOF/next source and normal season list passed. Live official185 metadata check retained developer identity and notice-only future updates. Experiment remains performance-failed/defaultOFF; no interpolation or all-format/long-duration claim. No screenshots, recordings, network, firmware or ADB-permission changes. Only owned upgrade staging files were cleaned after verification. CarPlay remains shelved; broader app updates remain unfinished.

# 2026-12-14 Hongguo developer upgrade to 0.2.188

User narrowed this run to developer Hongguo only; Aerial review stayed read-only and was stopped. Official188 source320975a835629ca8ec95bbe0bca3d7f89c867642 plus own UI5d9c68c622f707cf96b2e9908c870e7233ecd198 rebuilt with Go1.27.5, R8 9.6.1 and isolated JDK21.0.13.1+2. Signed/installed SHA25647af1985786ca3b740842075843457a3e52fda9d47ac23d2ff4e3496aa0d9fc2 matches device bytes; original developer identity and all preferences retained. Actual GoCore full identity verified.

Full188 Go, Python58/UI24/Java84+7314+266/upstream playback188 and exact APK API23 transport30/watcher15 passed. Actual episode5, original1080P/actual2x/danmaku, real pause/resume, paused35s immediate experimentalON/OFF, native restore, contain/window sizing, history35/resume and actualEOF/next episode after a normal near-end seek passed. Live official188 notice-only watcher passed. Experiment remains OFF/performance-failed;185 fallback retained. System task removal was recorded as clear-task-index/remove task rather than inferred as crash; normal reentry completed the stated checks. No screenshots, recordings, network/firmware/security or ADB permission changes. Historical all-format/long-term limitations remain.

# 2026-12-19 Hongguo 0.2.191 upgrade preparation

Official MPV0.2.191/code141/source f2d6c7213ea46ff5672bb79e72439363de4a8585 verified. Adapted source commit7b376847b474a1fd67c820b53ac70b5d9c62c56b. Full191 Go suite; owned Python58, UI24 and Java84+7314+266 passed. Official APK hash and signer verified; candidate developer APK SHA256 16191bf26af7852543d9efb118f77799e60e520a57118b48a9635a7cb189a389 signed and payload verified. This proves a prepared candidate, not TV installation.

TV was reconnected at192.168.50.182 and installed in place. Exact signed APK bytes, UID10037, first-install identity, version141 and running CoreVersion were verified. Runtime confirmed native MediaCodec/NDK output, 1080P, actual2x, AudioTrack and notice-only official191 status. CarPlay remains shelved; Aerial/other apps out of scope. No network change, screenshot, recording or ADB permission change.

Version lock and owned upgrade/acceptance documentation synced to the public branch in commit3ba70116c5aeb0d4f769756d5156a3b65d4ebc09; remote SHA matched. This does not count television installation as complete.

# 2026-12-20 Hongguo playback empty-response repair

Reproduced `VIDEO_MODEL_EMPTY` on MiTV4-ANSM0 at `/api/v1/play/info`: HTTP200 with 0 response bytes. The TV library record identified “布衣枭雄第四季” episode205, VID7694735775002266648. Current official signed profile on Mac resolved that same VID to complete 1080p media with full HEVC/AAC decode. TV logs showed repeated empty responses from the playback-model routes; profile revision2 and its official SHA256 matched the published signed profile, so there was no local profile drift.

Added one refresh/retry through the existing anonymous playback identity cache only when the signed profile returns VIDEO_MODEL_EMPTY. Existing cache provides concurrent registration sharing and its 10-minute refresh limit. Business errors, other parser failures and cancellation do not trigger it. Regression `TestNativeProfileRefreshesIdentityAfterEmptyModel` passed, along with the full `go test ./core/cmd/hongguotv ./core/internal/playbackprofile` suite.

Built official0.2.191 source plus owned UI and retry patch as dev2 source commit04bab52926fca42361e40cde7d49c0e0bcad886b. Official stable check at build/sign time remained v0.2.191/code141; official MPV APK SHA256fff77082997f69ede624429869bf8b4f4c9c45e22f32522be556a6dc229090ff. Signed dev2 candidate and TV-pulled installed bytes match SHA256 3bc4bd6168a1201f359c50bf1bbf41419f93556946eab965c9b151f600ccb5f0. UID10037, data directory and first-install timestamp2026-11-27 07:28:55 persisted; the prior dev1 APK remains as an external rollback artifact.

After a fresh core process, the TV returned HTTP200 for the same VID at the original1080P preference, with1920×1080 bytevc1 metadata. The TV core prepared 8,913,357 bytes, completed download/decryption, and served byte-range HTTP206. The media stream fully decoded as HEVC video plus AAC audio on the validation host. The app's visible TV player has not yet been observed rendering this episode; this remains a separate pending acceptance item. No TV Wi-Fi, DNS, firmware or ADB configuration was changed.
# 2026-12-20 Hongguo 0.2.192 consecutive-episode handoff

Official stable MPV 0.2.192/code142 was checked at the release and install/build gates; its API23/ARMv7 package SHA256 is `f40659383a64b91432942db16649f529e9d053900e33c69f80b5e7aee9f6ef8d`. Official source tag v0.2.192 resolves to commit `bc22d7ae17ac28062966f6055df5a66c422fd49b`.

Diagnosis: automatic next-episode playback allowed only 1200ms for a pending full-episode prefetch, then canceled it and re-resolved in the foreground. The 0.2.192 dev3 source commit `6d9d48eb4bc27c51a3e5ff0adab7892e5e1ba2d0` preserves the pending full prefetch for up to 6500ms only on automatic continuation; manual and range handoffs stay at 1200ms. Five transformer regressions, JavaScript syntax check, and full target Go package tests passed.

Signed 0.2.192-mars-dev3 is installed on MiTV4-ANSM0/API23/ARMv7. Candidate/installed APK MD5 matches; package reports version 0.2.192-mars-dev3 and retains UID/first install time 2026-11-27 07:28:55. Core runtime reports commit `6d9d48...`. Actual consecutive-episode visual frame/black-gap acceptance is still outstanding; no zero-black claim is made.

### 红果开发版自然切集：画面与取源分离

- dev3 实机：5→6 失败后手动重试恢复同一目标；7→8 已预取但仍有约 1060ms 的 WebView 黑底状态。没有实屏测光，也没有证据表明改 Wi-Fi 会缩短本地换源。
- dev4 候选已纳入可重复源码生成；定向回归、64 项 Python 和 24 项界面测试通过。电视旧版 WebView 已实测隔离样式，保留画面时隐藏海报、重置画面时显示、开播后隐藏。仍需验收安装字节、原适配、自然切集及长时稳定性。
- 覆盖安装前从同一 dev3 真机进程复核基线：目标第 2、3、4、5、7、8、10、11 集均为自然换集且整集预取已完成，开播总耗时分别为 1199、1059、1041、1012、1054、1073、999、1003ms，无前台取源。第 11→12 集仍停在 `VIDEO_MODEL_EMPTY`。保留这一失败作为独立恢复用例，不能以成功样本掩盖。dev4 核心产物已生成，不等于已签名或已部署。
- 后续已签名并部署 dev4，实际安装字节SHA256为 e4f1faa021529a4c2c5866d08f6b974e2142d89a2e564faaee63eca343881992，原身份保留。自然切集1072/900/962ms；无分集封面时海报在重置期间可见，开播后隐藏。硬解、1920×1080和2倍速实测保留。长时连播再次遭空片源，仍未通过。
- dev5 一次准备恢复候选已通过10项定向和6项原恢复测试，源码 da383dc442079de1c339e877f7fb723838c27bf1；外盘 source-recovery-192.IJVajz 正在构建，未安装。当前总体估算仍为82%，不得用构建或海报状态宣称所有问题解决。
- 后续 dev5 已签名部署；安装字节SHA256为7164cdcbd8fba105ee575b9077599b3069e51d37b9279b79a96d241b6f9135de，原UID／首次安装保留，运行核心匹配。经原历史记录恢复同剧，第12集已实际开播；自动取源失败后的单次恢复仍在观察，不提前标记通过。
- dev5 同剧从12集自然连续播放到16集，四次转换为852/909/998/894ms，均在换集前完成整集预取，保持2倍速。这段未出现取源失败，因此不算自动恢复路径的真机通过。源码修复已推送9a8135472306524d49d5341ae774824051909ca4，远端分支SHA核对一致；后续文档补录单独同步。
- 后续自然连播至23集；受控测试通过一次空响应后同集自动恢复，以及连续两次空响应停止（34秒无第三次请求）；撤销后手动同集恢复第24集正常。第二部剧483→484自然切集971ms，但发现质量标1080P、实际缓存媒体经ffprobe确认1280×720/30fps的差异，待沿清晰度选源链路核查，不能计作1080P验收通过。无新媒体落盘，无网络设置改变；总体仍82%。
- 同集720P候选同样为1280×720。尺寸解析的独立回归已复现：质量定义覆盖已知像素高度，且按实际高度直接生成菜单会丢失原1080P选项。dev6源码f65100df5086cd0ae457491564e73031b37dd0de已分离两种语义，64项工具测试通过；核心回归在外盘quality-dimensions-192.uyMppj/green.log仍进行中（本轮会话句柄96706），未安装dev6。尚无更高分辨率源的证明，不宣称画质已恢复。
- 针对性Go核心回归最终退出0（green.log），尺寸与原选源测试通过；现场稳定版仍为0.2.192，已发起完整核心套件，结果保存full-core.log。电视仍运行dev5，dev6未构建／安装。
- 完整Go核心套件后续通过：hongguotv包212.524s、playbackprofile包0.621s，退出0。自有修复已同步629d9b607b24944c0a58bd0027decdc7e1636606，远端SHA匹配。dev6安装候选在quality-dimensions-192.uyMppj构建中（工具句柄26455），尚未安装；后续先核验该构建终态，不重复启动。
- dev6构建／签名／覆盖安装均已完成，拉回字节SHA256=26f029df5b2abc08dd3d93c5c274de928a24ee923c8acaef2c4e730dd1093285；UID和首次安装时间保留，Go状态接口确认f65100d核心已运行。但同集1080P请求仍报告1280×1080，实机尺寸问题未修复。公共解析器的已知字段覆盖缺陷有红绿回归，仍需补查这条活动请求的原始字段／估值／缓存；不能盲目继续改其他解析分支。总体仍82%。
- dev7候选2e5f783448f670e3bbbca769f86a1d17c2f4feb4已改为在准备成功后的公共步骤只读容器尺寸。真实电视头部hvc1=1280×720，已验证作者修复规则启用并优先于普通配置。四来源／缓存组合旧版回归全红，新版针对性Go回归（含真实头部和损坏头部）通过，工具64项通过。完整核心测试句柄5444、独立构建句柄35212仍在进行；证据目录container-dimensions-192.MAL3oU，分别看full-core.log和build.log。不要重启已在途任务；电视仍dev6，未部署dev7。
- dev7 build/full suites completed successfully: core493.428s/profile0.598s. Signed/installed SHA2565b45af3ee64bb68c429a623ba478f5ee35487e3d2ffe5e3a5dd642e2fb211434, actual Go2e5f783448f670e3bbbca769f86a1d17c2f4feb4; original UID/first-install identity retained. Exact three adapter definitions/host references passed. Same original1080P query now1280×720 in Range and full modes, all quality options retained. dev7 natural transitions1133/1052ms;52 then failed while author rule check_failed/revision0. Existing check restoredrevision3, explicit same52 retry worked. One saved cold reentry restoredrevision3 without manual check. Initial rule-check cause, natural-failure automatic recovery and nonzero output-frame drops remain open. Evidence: external container-dimensions-192.MAL3oU; no screenshots, recordings or network/ADB setting changes. Overall estimate remains82%. Source commit890ae3e remote SHA verified; deployment receipts still to sync.
- dev7 follow-up: original sample series25→34 completed9 natural transitions (841–1079ms, median932ms); every target fully prefetched/no foreground lookup. Bounded300s passive observer recorded9successful responses, restored originalfetch; original1080P/actual2x/native hardware/defaultOFF retained. No new error in that run; output-frame drops, initialrule-check failure and physical/long-session acceptance remain open. Overall estimate now84% on this new live evidence; module8% and denominator unchanged. Final receipts narrative sync pending.
- dev8 diagnostics candidate80f9098a29954db55051d7728e7be82ade2eb4df: retain last author-rule failure stage/reason/time across successful rechecks; the original check_failed-only status genuinely failed the new regression. Added manual single-use pacing reads gated by the current diagnostic_id on existing UI diagnostics, without playback writes, timers or image sampling. Python42 checks passed. TV remains installeddev7; candidate build handle60451 and full-core check are running in external pacing-192.QY9kRX. Do not reinstall/restart these tasks on continuation. Overall84%, no new performance improvement claimed.
- dev8 complete core/profile suites passed81.867s/0.015s; candidate SHA256f807e4f5a0dd1bb742fec5afc3452b5c1e2aea0283b0e657a2cf690583cce652 passed certificate/payload verification and exact DEX checks for all three adapters plus pacing APIs. Source023f58d records implementation; TV installation now in flight (handle53255), not yet an installed claim. Saved actual current programme by matching unique UI title to history, episode58/position81.5, before installation. Resume identity remains host memory only. Continue the same install handle/receipts, do not repeatinstall.
- dev8 installed in place; exact signed/pulled SHA256f807e4f5a0dd1bb742fec5afc3452b5c1e2aea0283b0e657a2cf690583cce652, UID/first-install retained, actual Go80f9098 confirmed. Resume used the saved actual programme. New diagnostic caught a REAL startup failure: initialization/script_selftest_failed at1797783119437, ~3.437s after core started. Existing validation default is3s; this timing is suggestive, not proof of a deadline failure. No validator, crypto implementation or budget changed. Normal author-rule check restoredrepair/revision3 while retaining original failure fields, verifying post-recovery observability on real TV. Manual pacing sample linked to requested diagnostic_id reports vo frame dropping/audio sync/30fps source/1.0 corrections; native VO has no estimated-display-fps property. Actual2x and defaultOFF preserved. Need diagnose self-test timing/resource boundary without inspecting or altering signing algorithms or weakening validation. Overall84% unchanged.
- dev8 cold-start comparison: normal foreground startup and immediate Home/background startup both restoredrepair/revision3/up_to_date without failure; evidence startup-foreground.json/startup-background.json under pacing-192.QY9kRX. This does NOT establish foreground contention as the initial cause. Saved actual programme66/68.986 before comparison, restored same series afterward. A new synthetic infinite-loop self-test checks preservation of context.DeadlineExceeded through the validation boundary (no signing algorithm work). Baseline RED test handle48761 still running; deadline-red.log authoritative. Owned generator edits for preserving the timeout cause are pending; do not apply to vendor source before reconciling the RED result. Current TV remainsdev8. Overall84%.
- RED deadline test completed with expected failure: context deadline was reduced to script_selftest_failed (deadline-red.log). Candidate5df03c6b7e30fea38681caaa55ef102d0693c17d preserves context cancellation/deadline via an error wrapper at the self-test boundary; the exact same test now passes0.394s. Synthetic loop tests cancellation, no signing implementation or validation budget changes. Candidate dev9 build handle88987 and full core/profile/jsupdate suite handle13482 are active under external validation-deadline-192.kZSd5v; TV remainsdev8. Python related checks handle8431 pending collection. Resume the same handles, do not duplicate builds. Goja has no official releases; current publisher pin retained, remote HEADs checked as9812e7653544ed9005e2427a25ead865c32e9019/goja and85041cb04762ca2bc574b8375c2b22801c954477/goja_nodejs, not installed/upgraded. Overall84% unchanged.
- dev9 fullcore/profile/jsupdate suites passed201.059s/0.269s/163.339s; signed/pulled TV bytes match5a55908c73aae4977ea03900ff01bbf4e5821d54625a5abbc8b786a2ed78155c, actual Go5df03c6 confirmed with UID/first-install retained. First launch reproduced initialization/script_selftest_failed: context deadline exceeded, proving a real validation deadline failure (first-start.json). No crypto algorithm, validator acceptance, vector count or3s budget changed. Go child observed cpuset/top-app, CPU group root, nice-4, so simple background-process placement was not supported. Savedactualprogramme79/91.5 before update, then normal check/restoredsame series. Need fix cold initialization cost/order under the retained contract; do not merely remove checks, enlarge budgets or call warm-start success a cold-start repair. TVcurrentlydev9; all build/install handles terminal. Overall84% unchanged.
- dev9 repeated normal check during active2x also timed out (recovered-runtime.json retainsnative/revision0). Paused through normal video controls, confirmed actual_pause=true, then checked once: repair/revision3/up_to_date succeeded while retaining the earlier deadline failure (paused-check.json). No quality/speed preference changed; normal playback restored afterward. This supports resource contention but is not a root-cause fix. Next concrete candidate: expose an initialization-completion signal from existing repair.check and gate server readiness on local runtime bootstrap only (not remote check), so heavy initial WebView/content setup does not race bootstrap. Preserve generation/cancel guards and exact3s untrusted validation budget; test signal on failure/disabled cases and prove it precedes remote checks, then cold-start on TV. Do not substitute warm retries or a larger budget for cold-start acceptance. No such lifecycle fix has been implemented yet; TV remainsdev9, overall84%.
- dev10 candidate22fa28138cf3ef200091dc90f4982171512bd40c implements local-bootstrap readiness before HTTP/UI readiness, independently of remote update completion; disabled/failure/cancellation release startup and all original validation budgets/guards remain. Two original RED tests genuinely failed; three GREEN tests passed0.254s. Complete core/profile/jsupdate passed195.768/0.015/99.164s; Python42 passed. Signed candidate7e0bcf6ed972d483e544413a2510bc147b7856ed9337c1e7723ad3ae04eaa403 exact DEX/adapters verified. Install handle51569 is live under startup-order-192.p66CpW: reconcile it before any duplicate. Saved actual programme96/57.307 hostmemorydev10Resume. Profile helper completed15s without images, trace inui-playing-profile.json; no proved UI-only drop cause. Overall84% pending first-install and fresh-process acceptance, TV not yet claimeddev10.
- dev10 installed7e0bcf6ed972d483e544413a2510bc147b7856ed9337c1e7723ad3ae04eaa403/actualGo22fa281, identity retained. First install launch plus2fresh-process launches all automaticallyloadedrepair/revision3 withoutfailure fields/manualrecheck; restart1/2instance_ids differ, original96/57.307 intact. Evidence first-start.json/restart-1.json/restart-2.json in startup-order-192.p66CpW. This is bounded real cold-process acceptance with original3s validation, no retry/budget workaround; not an all-environment guarantee. Original programme resumed. Overall now86% on these3live results, module8% unchanged; remaining14% outputdrops/exceptionalcontinuation/multi-sourcephysical/long-runacceptance. All build/install/startup handles terminal.
- dev10 returned to original programme, still full original1080P preference/actual2x/mediacodec_embed+mediacodec/AudioTrack/smoothingOFF, no visibleerror; natural98/99 transitions1010/936ms fullyprefetched (resumed-runtime.json). Read-only thread load and15sWebViewCPU profile provide next-step data, not proof of a drop cause: renderer/compositor and an unnamed player thread are active, no single JS routine dominates; unchanged-bounds checks already exist in upstreambridge, so do not remove features or guess a redundant layout fix. Next investigate controlled same-source compositor impact or native pacing, preserving quality/speed and restoring every temporary UI probe. Source trace files/privateCPU data remain external, excluded fromGit. Currentscope86%, startupcaseboundedpass; goal remainsopen.
- dev10 compositor diagnosis completed (no installed-app change): first720p continuous-window VO-drop deltas4/3/0; incomplete1080p round was canceled by the probe's own wait/execution deadline and is NOT a product failure. Fixed probe lifecycle/phase-budget separation, preserved all original/incomplete records. Controlled history-cohort selection through normal episode UI then produced a valid same-file1920x1080 HEVC30fps2x overlapping-segment A/B/A:14/19/22 VOdrops over~5s each, identical1920x1080 visible/attached nativeSurface. Hiding the HTML overlay did not improve this sample; does not prove all UI costs irrelevant or physicalFPS. Full next prefetch was confirmed before sampling. Evidence compositor-probe-6.json andcompositor-restoration.json in externalstartup-order-192.p66CpW. Original programme154/62.879 restored through normal app flow; test cohort52 completion retained; full UI/originalfetch/1080P preference/actual2x/NDK1/Surface/AudioTrack/smoothingOFF verified, no errors. New owned toolprobe_hongguo_compositor.js passed syntax plus actualTV run; cleanup restores position/visibility/fetch and rejects source/size/speed changes. No screenshot/video or extra media saved.
- Native-source research: media-kitv1.1.11 pinsmpv78d43740f52db817d98bcf24fb30a76ab6fa13ff/FFmpeg6.0. Driver lacks display-feedback control; avoid fabricated60fps claims. FFmpeg6 decoder providesndk_codec (current1), notoperating_rate; wrapper hasconfigure/setFloat but no publicsetParameters function. CurrentappJNI registersJavaVM, so evaluate supported JNI/NDK same-native-surface comparison before unsupported flags or broad engine replacement. No backend/timing change implemented. Preserve same file/resolution/2x/audio+vo counter semantics, verify compatibility and rollback; do not hide UI or disable drops as a fix. Separate risk worth reproducing: MPV full-prefetch has fixed12s stability delay regardless remaining real time; v9 resumed58→59 required foreground resolve after near-end restore. Treat urgent short/2x/near-end preparation as a separate real regression, not evidence that this compositor test fixed playback. Overall86%, remaining14%, active goal intact.
- dev11 experimental candidate: added a developer-only requestNativeCodecProbe(diagnostic_id, javaBackend) using one immutable queued request and the existing same-source stop fence/payload. Exact current owner, native eligibility, player identity and output readiness are checked; the source/quality/speed/pause flags are copied, no preferences or clock/drop policies change. Per-session Java flag defaults absent/NDK1 and does not carry into ordinary next-source payloads. Python44 generation/guard checks passed; actualAPI23 and performance remain unverified. Go source remains22fa281 unchanged; only versionldflag and Android transport instrumentation differ. Candidate build95710 active in externalcodec-backend-192.6Z4lsw; reconcilebuild.exit/log/receipt before duplicating. No fullGo rerun for unchangedGo source. Probe script matches one complete local file, full UI, same coded shape/audio/2x, audio+vo counter policies; cleanup explicitly restoresNDK1 and prior position and reports cleanup failures. TVstilldev10, overall86%.
- dev11 signed candidate de08e2b91c25d450bf1ed30f294adf46a182edb7b2cd961bd27eaf77d73ecae2 passed payload/certificate and exactDEX verification (3owned adapters plus codec probe symbol, both backend option literals). Install handle13170 active in codec-backend-192.6Z4lsw; do not duplicate. Actual current programme40/4.833 saved as codecResume and finished52 cohort saved as codecCohort in hostmemory; no installation claim until install-verification/status. Build95710 terminal0. New probe script syntax passed; pending actualUI ABI/default/stale-owner/JNI performance and cleanup checks. Overall86%, TVlastverifieddev10.
- dev11 installed/pulled SHAde08e2b91c25d450bf1ed30f294adf46a182edb7b2cd961bd27eaf77d73ecae2/actualCoredev11-22fa281; UID/firstinstall preserved, startuprepair3/no failure. API23 null/stale-owner requests left same owner/load/defaultNDK1. Valid same-complete-file1920x1080/HEVC30/2x/fullUI/audio-sync+vo-policy NDK/JNI/NDK samples65/86/49 drops per~5s, same file asserted, resolution/audio/surface/source preserved. JNI0 worse; retainNDK1. Cleanup confirmedNDK1 and position. Originalprogramme40/4.833 then restored through normalapp flow; verify ongoing state before finalhandoff. Evidence codec-backend-192.6Z4lsw/probe-complete.json. Go sourceunchanged fromdev10; no redundant fullGo rerun; Python44/smali/sign/payload/runtime checks passed. All build/install handles terminal.
- Hardware isAmlogic (not assumedMStar), kernel3.14.29, codecsOMX.amlogic.hevc.decoder.awesome/avc, configured4K limits and reported1080p148/149fps do not prove achieved speed or a30fps ceiling. Read-onlyvdec/vframe/sysfs data available. Publicvendor-source frame_rate read resets window and its frame_count includes repeats/multiple toggles, so no physicalFPS claim fromVF.fps. Rawdriver sample98364.63→98369.64:new1233→1534/toggle2301357→2301658/drop408245→408392 lacks explicitsame-owner proof and mustnotbe used as finalphysicalFPS. Savedrawsample2. No sysfswrites. Currentnextstep: investigate nativepresentationtiming with trustworthy independent metrics; if tryingdisplay-sync/overridefps, keep all originaloptions and never equate a different drop-counter policy with improved deliveredframes. Source-onlybackport/library work not yet started. Overall86%, active fullgoal14%remaining.
- Finalcleanup: previous cohort state had advanced during normal playback/season navigation, so restored the exact backed-up52/completed/55.937 progress via normal library API with current owner; cohort-restored.json confirms. Original programme returned and final-restored-runtime.json verifies programme match, cohort completion, actual2x/NDK1/Surface/1080P preference/smoothingOFF/repair3/noerror. No experimentalbackend persists in preferences. Default app remainsdev11 instrumentation with sameGo22fa and prior startup fix; no throughput gain or physicalFPS claim. All test/control handles terminal, goal86%/14%stillopen.
