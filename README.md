# TESS-AI-AGENT

本仓库整理了使用 Codex 和 TESSNG 内置 Agent + DeepSeek 完成交通仿真建模、信控配置、数据分析与知识问答的示例。

每个案例目录通常包含：

- `提示词.txt`：执行案例时使用的原始提示词。
- `*.tess`：案例路网文件，可用 TESSNG 打开查看或继续编辑。
- `*.csv` / `*.png` / `*.md`：部分案例的分析结果、截图或说明文档。
- `work/` / `output/`：二次开发、仿真运行或优化实验产生的代码与结果。

## 案例目录

### Codex 案例

- `codex-1-创建交叉口`
- `codex-2-创建发车点决策点决策路径`
- `codex-3-创建信控系统`
- `codex-4-创建检测器`
- `codex-5-车辆轨迹数据分析`
- `codex-6-单点信控优化`
- `codex-7-知识问答`
- `codex-8-二次开发路网建模`
- `codex-9-二次开发单点信控优化`

### 内置 Agent + DeepSeek 案例

- `内置Agent+deepseek-1-创建交叉口`
- `内置Agent+deepseek-2-创建发车点决策点决策路径`
- `内置Agent+deepseek-3-创建信控系统`
- `内置Agent+deepseek-4-创建数据采集器`
- `内置Agent+deepseek-5-创建节点`
- `内置Agent+deepseek-6-车辆轨迹数据分析`
- `内置Agent+deepseek-7-知识问答`

## 使用方式

1. 打开任意案例目录，先阅读 `提示词.txt`，了解任务目标和 Agent 输入。
2. 使用 TESSNG 打开目录中的 `.tess` 路网文件，查看建模结果。
3. 对于数据分析类案例，可查看同目录下的 `csv`、图片或说明文档。
4. 对于二次开发类案例，可查看 `work/`、`output/` 或子项目中的代码和结果文件。

## 说明

- 本仓库用于展示 AI Agent 辅助 TESSNG 建模、仿真分析和二次开发的案例流程。
- 提示词和案例路网仅用于学习、测试与复现，不包含 API Key 或私有授权信息。
- DeepSeek 相关案例默认通过 TESSNG 内置 Agent 使用，实际模型配置以本地 TESSNG 环境为准。
