# TESSNG 交叉口二次开发示例

这个示例面向水循环同学，使用 Python 二开方式在 TESSNG 中自动创建一个最小四路交叉口，包含：

- 8 条路段：4 个进口、4 个出口
- 12 条连接段：每个进口各 1 条左转、1 条直行、1 条右转
- 4 个发车点：分别布设在四个进口路段

## 文件说明

- `main.py`：启动 TESSNG，并把插件挂载进仿真核心
- `MyPlugin.py`：顶级插件入口
- `MyNet.py`：路网插件，负责创建交叉口
- `MySimulator.py`：仿真插件，负责设置基础仿真参数

## 运行环境

- Python 解释器：`D:\Anaconda\envs\tess\python.exe`
- TESSNG 安装目录：`D:\TESSNG\V5.0.0`

我在本机做了两次验证：

- 终端里直接裸执行 `import tessng` 会报 DLL 缺失
- 先导入 `PySide2`，再导入 `tessng` 可以成功

因此 `main.py` 里采用了更稳妥的启动顺序：先加载 `PySide2`，再加载 `tessng`，并额外把 `D:\TESSNG\V5.0.0` 注入 `PATH` 和 DLL 搜索目录。

## 运行方式

在 PowerShell 中执行：

```powershell
cd C:\Users\Administrator\Desktop\tessng_intersection_demo
& "D:\Anaconda\envs\tess\python.exe" .\main.py
```

## 代码逻辑

1. `afterLoadNet` 判断当前路网是否为空。
2. 若为空，则自动创建 8 条进口/出口路段。
3. 基于 4 个进口，分别创建左转、直行、右转连接段，共 12 条。
4. 在四个进口上创建发车点，并为每个发车点添加发车间隔。

## 交叉口拓扑

- 西进口：可去东出口、南出口、北出口
- 东进口：可去西出口、北出口、南出口
- 北进口：可去南出口、西出口、东出口
- 南进口：可去北出口、东出口、西出口

## 重要说明

- 这个示例重点演示“通过代码创建路段、连接段、发车点并形成交叉口拓扑”。
- 我没有在代码里继续绑定决策点和转向比例，原因是你的当前需求先聚焦建网对象本身；如果你下一步要做左直右流量分配，我可以继续补 `createDecisionPoint`、`createDeciRouting` 和比例配置。
- `createConnector` 里的车道序号使用文档示例的 1-based 写法；如果你本机版本对左右车道定义和编号约定有特殊设置，建议创建后在界面里看一下车道连接是否符合预期。

## 结合 TESSNG AI skill 的建议

如果你后面想让外部 Agent 直接驱动 TESSNG AI 查询本机工具能力，先走这条发现链路：

```powershell
TESS_AI_CLIENT.exe status --json
TESS_AI_CLIENT.exe agent-manifest --json
TESS_AI_CLIENT.exe tools --read-only --names-only --json
```

这部分不影响当前 Python 二开示例运行，只是为了后续把“AI 接入”和“二开插件”串起来。
