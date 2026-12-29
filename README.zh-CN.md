# HuaiDJ Live Agent Bridge

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [下载 v1.1.0](https://github.com/huaidj/live-agent-bridge/releases/tag/v1.1.0) · [工具参考](docs/TOOLS.md)

> **当前分支是 Live 13 预览版** · 下方下载链接指向稳定版。要测试本分支，在源码目录运行 `uv venv --python 3.12` 和 `uv pip install .`，在独立测试库中配套使用同一版本的远程脚本与 Max 文件。Live 13 实机验证待完成。
>
> 编辑前检查 `clip_kind` 和 `notes_supported`。[Live 13 更新说明](https://www.ableton.com/en/release-notes/live-13-beta/)列出了 `midi_clip_type`。编号暂参考[社区实现](https://github.com/ahujasid/ableton-mcp/blob/main/MCP_Server/server.py)，0 为钢琴卷帘，1 为步进音序。步进片段和未知类型会阻止音符操作。旧版 Live 缺少此属性时沿用原有 MIDI 接口。 偏好设置优先查找 Live 13。设置 `ABLETON_LIVE_MAJOR=12` 可限定只读取 Live 12 的偏好。
>
> 新版 Max 面板显示本机端口和连接数。请保留同一版本的七个文件。面板仍待 Live 实机验收。

让 Agent 或终端读取 Live 工程，查看轨道和设备、预览 Max for Live 参数调整，或按工程速度查找本机的 Splice 底鼓。MCP、JSON 命令行和 Agent Skill 共用一份工具清单。

| 选择入口 | 工具数 | 适合的任务 |
| --- | ---: | --- |
| [Live Agent Bridge](.agents/skills/huaidj-live-agent-bridge/SKILL.md) | 85 | Live 工程、MIDI、混音、插件、Max for Live 和本机 Splice 样本 |
| [Splice in Live](.agents/skills/huaidj-splice-in-live/SKILL.md) | 2 | 只读检查本机集成状态、搜索已有样本 |

完整版已包含两个 Splice 工具。同一个客户端选一个入口即可，避免重复加载。

## 不启动 Live 也能试

准备 Git 和 Python 3.11 或更高版本。克隆后，macOS 或 Linux 用户依次运行 `python3 -m venv .venv` 和 `source .venv/bin/activate`。Windows PowerShell 用户运行 `py -3.12 -m venv .venv` 和 `.\.venv\Scripts\Activate.ps1`。

```sh
git clone --branch v1.1.0 --depth 1 https://github.com/huaidj/live-agent-bridge.git
cd live-agent-bridge
# 在这里创建并激活虚拟环境
python -m pip install .
live-agent-bridge call lom_catalog --args '{"query":"tempo"}'
python scripts/agent.py
```

查询会列出 Live 对象模型中与速度有关的成员。最后一条命令输出本机 MCP 的绝对路径和参数。只需要 Splice 时改用 `python scripts/agent.py --splice`。配置后重新加载客户端。完整版示例会等到需要时再索引样本。

支持项目 Skill 的客户端可从 `.agents/skills` 发现入口。要安装到 Codex 个人目录，运行 `python scripts/agent.py --skills-dir ~/.codex/skills`。单独安装 Splice Skill 时加 `--splice`。已有同名目录会保留。[给 Agent 的接入说明](docs/AGENT-SETUP.md)

## 查找本机 Splice 样本

```sh
splice-in-live call splice_status
splice-in-live call splice_search --args '{"query":"kick","bpm":124,"limit":5}'
```

搜索依据目录和文件名推测速度、调性及循环类型。默认检查专用目录，包括 Live 内置集成的 Download 目录和样本位置下的 Splice 子目录。自定义目录或平铺存放的样本可用 `SPLICE_SAMPLE_DIRS` 指定专用目录的绝对路径，替代自动查找。多目录在 macOS 和 Linux 用冒号分隔，在 Windows 用分号分隔。混合目录中的文件来源无法可靠判断。

本机入口不登录账号、不下载、不扣点，也不接管 Live 的内置面板。只有设置 `SPLICE_ACTIVITY_HINTS=1` 才读取本地活动日志。在线搜索可单独连接 [Splice 官方 MCP](https://support.splice.com/en/articles/14442749-getting-started-with-the-splice-mcp-server-beta)。下载之前请先核对点数。

## 连接 Live 或 Max for Live

在 Windows、Intel Mac 或 Apple Silicon Mac 上使用测试工程。本机端口没有内置身份验证，请只监听回环地址并连接可信客户端。

1. **Live** · 运行 `live-agent-bridge install --no-reload`。在空闲的控制面栏选择 **AgentBridge**，输入输出都设为 None。运行 `live-agent-bridge doctor` 和 `live-agent-bridge call get_session --args '{"fresh":true}'` 验证。控制面使用 9890 端口。
2. **Max for Live** · 运行 `live-agent-bridge install-max`，在测试工程的 MIDI 轨上加载一个 [LOM API Bridge](companion/README.md)。运行 `live-agent-bridge call m4l_bridge --args '{"action":"status"}'`，核对 `connected` 和 `readiness.bootstrap.runtime_ready` 均为真。设备使用 9878 端口。保留已有的其他版本，用 `--destination` 指定新目录即可并存。
3. **自定义用户库** · 安装和运行时都将 `ABLETON_USER_LIBRARY` 设为实际用户库路径。如需重启 Live，先保存工作。

## 命令行和写入保护

用 `list` 查看工具，用 `describe TOOL` 查参数和权限，用 `call TOOL --stdin` 接收 UTF-8 JSON。`session` 每行接收一条 JSON 请求，保持订阅，遇到首个错误即停止。

```jsonl
{"id":1,"tool":"get_session","arguments":{"fresh":true}}
{"id":2,"tool":"m4l_bridge","arguments":{"action":"get","path":"live_set","object_type":"Song","member":"tempo"}}
```

命令行修改需显式加 `--write`。M4L 的 set 和 call 默认预览，执行时还需传 `"write":true`。先核对目标，修改后重新读取。连接中断时修改可能已生效，结果不明时不要自动重试。

## 开发和测试

安装开发依赖 `python -m pip install ".[dev,audio]"`，然后运行 `python -m pytest -q`。改动工具后重新安装，再运行 `python scripts/agent.py --sync` 与 `python scripts/agent.py --splice --sync` 更新两份 Skill 索引。

[云端开发容器](.devcontainer/devcontainer.json)和[四平台检查](.github/workflows/agent-interfaces.yml)覆盖打包、MCP 标准输入输出、命令行及模拟设备。Linux 可做离线和 Agent 开发。实机验收需要安装 Live 的电脑。另见[历史 Windows 实测](docs/VERIFICATION.md)、[验收步骤](docs/ACCEPTANCE.md)及 [MIT 许可](LICENSE)。
