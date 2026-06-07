# 更新日志

本项目所有重要变更都会记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 计划中
- v1.1.0: 真实 PDF/EPUB 解析（pypdf/python-docx）
- v1.2.0: JSON Schema 运行时校验
- v1.3.0: 演示数据主题可配置（环境变量切换）

## [1.0.1] - 2026-06-07

### 修复
- **集成测试**: `test_integration.py` 与 `test_concept_mapper.py` 改用包内导入
  (`from tools.xxx import ...`)，解决相对导入导致的 6 个测试失败
- **CLI 演示模式**: `tools/anki_generator.py` 硬编码的 Linux 路径
  `/mnt/agents/output/...` 替换为跨平台 `./output/reading_anki_demo.csv`
- **类型检查**: `tools/reading_pipeline.py` 中 `mem_path` 可能为 `None`
  的情况加显式类型注解与运行时空值检查
- **类型检查**: `tools/kg_mapper.py` `conflicts = []` 缺类型注解
- **类型检查**: `tools/reading_pipeline.py` `results["outputs"]` 索引赋值
  不支持问题，新增显式 `Dict[str, str]` 注解
- **死代码**: 移除 `print(f"总耗时: 待计算")`，替换为实际计算的
  `elapsed_seconds` 字段
- **报告内容**: `_generate_report` 新增"实践映射"和"批判性分析 (风险评估)"
  章节，与 schema 中定义的字段对应
- **CLI choices**: `--type` 参数补齐 schema 定义的 `news` 和 `book` 选项

### 变更
- 移除未使用的 `pandas` 依赖（requirements.txt）
- `black` 应用于 4 个文件（其余 4 个原本就合规）
- 安装 mypy stub 包：`types-PyYAML`、`types-requests`

### 新增
- `config/skill_config.yaml.example` 模板文件（占位符 + 注释）
- `pyproject.toml`（setuptools 打包元数据 + 4 个 CLI 入口点 + 可选依赖分组）
- `.github/workflows/ci.yml`（pytest + mypy + black + CLI 烟雾测试，矩阵 Python 3.9-3.12）
- `AGENTS.md`（面向 agentic coding agents 的工作指南）

## [1.0.0] - 2026-06-06

### 新增
- 初始发布：苏格拉底阅读器、概念映射器、对抗性阅读器、知识图谱映射器
- CogMem-Pro 记忆对象生成与本地 YAML 存储
- Anki CSV/JSON 卡片导出
- 五维本体框架支持
- 完整阅读流水线编排（`ReadingPipeline`）
- 三个完整工作流示例（管理行为、教育政策、技术文档）
- 单元测试与集成测试（pytest + unittest 兼容）

[Unreleased]: https://github.com/your-org/ai-reading-suite/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/your-org/ai-reading-suite/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/your-org/ai-reading-suite/releases/tag/v1.0.0
