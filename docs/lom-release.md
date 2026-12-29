# HuaiDJ LOM API Bridge · 独立发布矩阵

**当前为离线候选，禁止直接发布。** 应用包版本 `1.1.1.dev13+panel.2` 仅供区分测试件。正式验收目标为 Live 12.4.17 和随包 Max 9.1.5，需从实际宿主核实。Live 13 Beta 单列。正式版必须从审定的稳定代码、版本及原生设备重新生成并核对，不能把开发包改名发布。

基线为 [PR #2](https://github.com/huaidj/live-agent-bridge/pull/2) 的 `6f808300e6261ed3b074ceebab0cdd8bc90e9931`。[历史四平台运行](https://github.com/huaidj/live-agent-bridge/actions/runs/52446399684) 各通过 1 项入口和 295 项回归，只对应此基线。当前 SHA 和实际作业见随包证据。原 PR 叠在 #1 上，发布前须独审依赖与 Beta 改动，不能直接合入整条预览分支。

| 项目与依据 | 当前证据 | 负责人和下一步 | 通过标准 | 停止条件 |
|---|---|---|---|---|
| 载荷，docs/bridge-payload.json | 离线 wheel 安装、中文路径、七文件逐字节比较 | 云端核对 CI，目标机用下方脚本复核 | 版本、七摘要和内嵌图一致，重复安装不改文件 | 混装、缺件、链接、额外脚本、版本漂移 |
| 监听，tests/bridge_panel.cjs | 真实 127.0.0.1 临时端口，模拟 Max，交换 readiness 帧 | 本机单线核实 Node 与 Max 的就绪来源 | 一份监听，native_ready 与 runtime_ready 都为真且无 bootstrap_error | 端口冲突、仅 TCP 成功、旧目标 |
| 心跳、重连与关闭 | 驱动真实 3 秒回调及模拟 8 秒计时器，双连接周期和迟到事件 | 本机记录空白 Set 的断开及恢复时间 | 断开客户端回到 Ready，心跳丢失后 Offline 且旧端口清空，关闭后不复活 | 假就绪、旧连接数、自动重播请求 |
| [Presentation](https://docs.cycling74.com/userguide/m4l/live_userinterfaces/) | 236 × 158、单 jsui、零出口，边界点击与断线保持折叠状态 | 本机普通及高 DPI 截图 | 无节点或电线，点击只切换视图 | 裁切、误触、修改参数或 Set |
| MIDI 直通 | 检查对象文本、直接连线及内嵌补丁图，只验结构 | 本机用隔离 MIDI 监视器比较输入与输出 | 单个测试控制器事件的通道、编号、数值、数量一致，无额外事件 | 丢失、重复、反馈、播放、录音或外部路由 |
| [原生冻结](https://docs.cycling74.com/userguide/m4l/live_freezing/)与回退 | 待验，仓内 .amxd 是原有容器 | 本机另存并独立复开，再由独审复核摘要和回退记录 | 同一冻结件脱离原目录可用，回退恢复旧版 | 依赖源目录、摘要变化、未经授权的工程或无法回退 |

## API 边界

[官方 LOM](https://docs.cycling74.com/apiref/lom/) 标注 Live 12.4.5。[Live 12 正式说明](https://www.ableton.com/en/release-notes/live-12/) 在 12.4.15 增加 Clip 的 root_note、scale_name、scale_mode、scale_intervals。仅靠版本号不能判断当前对象可用。通过 [LiveAPI.info](https://docs.cycling74.com/apiref/js/liveapi/) 和 capabilities 核实成员，四项新增属性的 MCP 路径在信息缺失、过期或拒绝访问时停止。直接 TCP 不经过 MCP 的检查。

| 操作 | 允许范围和证据 |
|---|---|
| get | 授权后在一次性空白 Set 读 Song.tempo 比对界面，先 resolve。无目标报不可用，不填零。 |
| set | 仅作离线模拟。真实变更另行授权，须确认目标、旧值和新值并读回。 |
| observe | 仅限 LOM 允许的属性。[通知回调不能改 Set](https://docs.cycling74.com/reference/live.observer/)。在同一客户端 poll、unobserve，断线后废弃旧订阅。 |
| call | 逐函数核准。标为非变更的函数也可能实际执行。此次本机卡不调用，超时不重试。 |

Live 13 Beta 的 midi_clip_type、暂定枚举和音符操作限制单独记录，未稳定的 API 不作为 Live 12 门槛或正式支持声明。参考 [Beta 说明](https://www.ableton.com/en/release-notes/live-13-beta/)。本设备无须 C/C++ SDK。

## 目标机核验卡

1. 本机唯一操作者记录 OS、CPU、Live、实际 Max、Git SHA、安装来源和旧版摘要。使用独立空白 Set，停止运输和录音，关闭外部 MIDI 输出与反馈。不要打开已有项目。并行验收窗口未释放时等待。
2. 用隔离 Python 环境安装随包候选 wheel。用 `live-agent-bridge install-max --destination NEW_STAGE` 暂存到全新路径。执行 `python scripts/verify_lom_stage.py NEW_STAGE`，保存 JSON。脚本只读文件，不启动 Live。不要覆盖旧版或向原目录添文件。
3. 按 [原生制作说明](bridge-panel.md) 从副本另存，检查 Presentation、MIDI 线、node.script 唯一实例、依赖列表和动态 schema。冻结后另存到暂存目录以外。执行 `python scripts/verify_lom_stage.py NEW_STAGE --native FROZEN.amxd` 记录 SHA256。它不判断文件是否有效或已成功冻结。
4. 在无原脚本搜索路径的干净环境独立复开同一个文件。再次核验时附加 `--expected-sha256 DIGEST`。依次检查屏幕、单客户端连接与重连、MIDI 监视、关闭释放。不要启动第二份真实桥制造冲突。脚本始终保留 native_acceptance=pending，验收结论由操作者附证据签字。
5. 回退时断开测试客户端，移除测试实例，关闭一次性 Set 不保存，恢复原客户端与匹配的旧设备目录，核对备份摘要、单实例和就绪。失败立即停止，留存脱敏记录。

| 真实平台 | 冻结件摘要 | 原生复开与面板 | MIDI 及重连 | 回退 | 操作者 / 独审 |
|---|---|---|---|---|---|
| Windows x64 | 待填 | 待验 | 待验 | 待验 | 待签 |
| macOS Intel | 待填 | 待验 | 待验 | 待验 | 待签 |
| Apple Silicon M1 | 待填 | 待验 | 待验 | 待验 | 待签 |
| Apple Silicon M3 | 待填 | 待验 | 待验 | 待验 | 待签 |

Linux 只验证工具和服务。GitHub arm64 作业无法证明特定机型已完成验收。仅在目标范围内的原生证据、稳定版本复验、独审及回退均通过后，另走正式发布流程。
