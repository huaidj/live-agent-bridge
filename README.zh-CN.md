# Live Agent Bridge

[English](README.md) · 简体中文 · [繁體中文](README.zh-TW.md) · [下载 v1.0.0](https://github.com/huaidj/live-agent-bridge/releases/tag/v1.0.0)

让支持 MCP 的助手在本机读取 Live 的轨道、片段、设备和播放状态，按需写入 MIDI、修改编排并回读结果。

```mermaid
flowchart LR
    A["Agent / 助手"] --> B["Local MCP / 本机服务"]
    B --> C["Remote Script / 控制面"]
    B -.-> D["Max for Live / 可选"]
    C --> E["Live Set / 工程"]
    D --> E
```

默认通过 AgentBridge 控制面连接 Live，支持标准输入输出和本机 HTTP。需要另一条 LiveAPI 路径时再安装 [Max for Live 配套设备](companion/README.md)。可用功能取决于 Live 版本和设备。参考曲分析还需要本地 CLAP 模型。

## Windows 快速开始

准备 Git、Python 3.11 或更高版本和 Live 12。实测环境为 Windows 与 Live 12.4.16 Suite。先保存工作，只用测试工程。以下命令会安装本地控制面。

```powershell
git clone --branch v1.0.0 --depth 1 https://github.com/huaidj/live-agent-bridge.git
Set-Location live-agent-bridge
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e '.[audio]'
& .\.venv\Scripts\live-agent-bridge.exe install --no-reload
```

打开 Live 设置中的 Link、Tempo & MIDI，选择空闲控制面并设为 **AgentBridge**，输入输出都选 **None**。如果列表中没有它，保存后重启 Live。再检查连接。

```powershell
& .\.venv\Scripts\live-agent-bridge.exe doctor
```

先确认能读取测试工程的轨道，再授权具体编辑。只连接可信客户端。连接失败先检查控制面、版本和本机服务。更多配置和限制见[英文完整指南](README.md)，反馈时附上去除私人信息的复现步骤。[MIT 许可](LICENSE)。
