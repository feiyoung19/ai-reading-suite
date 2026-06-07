# AI-Enhanced Reading Suite (AI阅读增强套件)

## 项目概述

本项目是一个面向大模型智能体系统的**结构化阅读技能套件**，将AI赋能的高效阅读学习方法体系化为可复用的Skill模块。核心设计原则：

- **认知科学驱动**：融合苏格拉底诘问法、费曼学习法、概念层级理论
- **工程化交付**：标准化Schema、可复用Prompt、自动化工具链
- **知识资产化**：阅读产出直接沉淀为Anki卡片、知识图谱节点、CogMem-Pro记忆
- **情境感知**：自动关联用户当前项目、已有知识库、会议日程

## 核心特性

| 特性 | 说明 | 对应文件 |
|-----|------|---------|
| 🔍 苏格拉底对话 | 4拍追问结构（澄清→映射→反诘→升华） | `prompts/socratic_reader.md` |
| 🗺️ 概念层级映射 | 上位/同位/下位概念树 + Anki自动生成 | `prompts/concept_mapper.md` |
| 🛡️ 对抗性阅读 | 5维度批判矩阵（证据/假设/偏差/操作/冲突） | `prompts/red_team_reader.md` |
| 🗄️ 知识图谱化 | 自动生成本体节点、SPARQL语句、CogMem-Pro记忆 | `prompts/reading_to_kg.md` |
| 🧠 智能路由 | 自动识别用户意图，选择最优子技能 | `prompts/hybrid_router.md` |

## 目录结构

```
ai-reading-suite/
├── SKILL.md                    # 主技能入口（调度器）
├── README.md                   # 本文件
├── prompts/                    # 核心Prompt定义
│   ├── socratic_reader.md      # 苏格拉底对话阅读
│   ├── concept_mapper.md       # 概念层级映射
│   ├── red_team_reader.md      # 对抗性阅读
│   ├── reading_to_kg.md        # 阅读→知识图谱转换
│   └── hybrid_router.md        # 混合意图路由
├── schemas/                    # 数据Schema定义
│   ├── reading_session.yaml    # 阅读会话记忆结构
│   ├── concept_hierarchy.json  # 概念层级输出格式
│   ├── anki_card_schema.json   # Anki卡片Schema
│   └── kg_mapping_schema.yaml  # 知识图谱映射Schema
├── tools/                      # 工具脚本
│   ├── __init__.py             # 包初始化
│   ├── anki_generator.py       # Anki卡片生成器
│   ├── memory_writer.py        # CogMem-Pro记忆写入
│   ├── kg_mapper.py            # 知识图谱映射器
│   └── reading_pipeline.py     # 完整阅读流水线
├── examples/                   # 完整使用示例
│   ├── 管理行为_第5章_完整示例.md
│   ├── 教育数据治理政策_完整示例.md
│   └── 技术文档_快速阅读示例.md
├── tests/                      # 测试用例
│   ├── test_socratic_reader.py
│   ├── test_concept_mapper.py
│   └── test_integration.py
└── config/                     # 配置文件
    ├── skill_config.yaml
    └── prompt_templates.yaml
```

## 安装与配置

### 环境要求
- Python 3.9+
- 依赖包：PyYAML, pandas, requests

### 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/your-org/ai-reading-suite.git
cd ai-reading-suite

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置
# 复制配置文件模板
cp config/skill_config.yaml.example config/skill_config.yaml
# 编辑 config/skill_config.yaml，填入您的API端点和认证信息
```

### 配置文件说明

`config/skill_config.yaml`:

```yaml
# CogMem-Pro 记忆系统配置
cogmem:
  api_endpoint: "http://localhost:8000/api/v1"
  api_key: "your-api-key"
  memory_dir: "./cogmem/reading"

# 知识图谱配置
knowledge_graph:
  endpoint: "http://localhost:3030/edu-ontology"
  graph_name: "http://your-ontology.edu"
  username: "admin"
  password: "admin"

# Anki配置
anki:
  deck_name: "AI阅读::默认"
  export_dir: "./output/anki"
  card_types: ["concept", "relation", "scenario"]

# LLM配置（用于本地Ollama）
llm:
  base_url: "http://localhost:11434"
  model: "qwen2.5:14b"
  temperature: 0.3
  max_tokens: 4096

# 用户身份配置
user_context:
  identity: "高校教务处副处长"
  current_projects: ["教务数据治理", "AI+HI汇报"]
  ontology_framework: "五维本体"
  knowledge_base: ["高等教育管理", "AI系统开发", "教育治理"]
```

## 使用方式

### 方式1：作为大模型Skill直接调用

将 `SKILL.md` 及 `prompts/` 目录下的文件加载到您的智能体系统中：

```python
from skill_loader import SkillLoader

loader = SkillLoader()
skill = loader.load("ai-reading-suite/SKILL.md")

# 调用苏格拉底阅读
result = skill.execute("socratic_reader", {
    "material": "西蒙《管理行为》第5章内容...",
    "reader_context": {
        "identity": "高校教务处副处长",
        "current_project": "教务数据治理"
    }
})
```

### 方式2：命令行工具

```bash
# 完整阅读流程
python tools/reading_pipeline.py \
    --material "path/to/paper.pdf" \
    --mode socratic \
    --output-dir ./output

# 仅生成Anki卡片
python tools/anki_generator.py \
    --input "path/to/notes.md" \
    --deck "AI阅读::高等教育管理" \
    --output ./output/anki_import.csv

# 写入CogMem-Pro记忆
python tools/memory_writer.py \
    --input "path/to/reading_session.yaml" \
    --cogmem-url http://localhost:8000
```

### 方式3：集成到数字员工工作流

在您的CrewAI或MaxKB工作流中引用：

```yaml
# CrewAI 任务定义示例
tasks:
  reading_task:
    description: "阅读并分析{{material}}"
    agent: "笔椽"  # 您的数字员工
    skill: "ai-reading-suite/socratic_reader"
    output_schema: "schemas/reading_session.yaml"
    next_tasks: ["concept_mapping", "kg_writing"]
```

## 工作流示例

### 示例1：经典著作深度阅读（西蒙《管理行为》）

```
Step 1: 用户输入材料 + 身份背景
   ↓
Step 2: hybrid_router 识别为"经典著作"类型
   ↓
Step 3: 激活 socratic_reader（4拍追问）
   ├─ 拍1: 文本细读问题（2-3个）
   ├─ 拍2: 实践映射问题（2个，连接教务场景）
   ├─ 拍3: 反诘挑战问题（1个边界条件测试）
   └─ 拍4: 输出结构化YAML（核心论点+概念层级+Anki卡片）
   ↓
Step 4: 用户确认/修正核心论点
   ↓
Step 5: 激活 concept_mapper
   ├─ 生成概念层级树（Markdown）
   ├─ 生成Anki导入包（CSV，含概念卡/关系卡/情境卡）
   └─ 生成知识图谱映射建议（YAML）
   ↓
Step 6: 用户确认映射关系
   ↓
Step 7: 激活 reading_to_kg
   ├─ 生成CogMem-Pro记忆对象（YAML）
   ├─ 生成SPARQL插入语句
   └─ 自动关联已有记忆和项目
   ↓
Step 8: 输出完整学习资产包
```

详见 `examples/管理行为_第5章_完整示例.md`

### 示例2：政策文件快速批判

```
Step 1: 用户输入政策文件
   ↓
Step 2: 激活 red_team_reader
   ├─ 证据强度评级
   ├─ 隐含假设清单
   ├─ 可操作性评估
   └─ 与现有项目冲突矩阵
   ↓
Step 3: 输出：可直接提交给领导的《政策影响评估简报》
```

详见 `examples/教育数据治理政策_完整示例.md`

## 核心设计原理

### 1. 四层阅读法

| 层级 | 目标 | AI角色 | 人类角色 | 输出物 |
|-----|------|--------|---------|--------|
| 输入层 | 多模态捕获 | 预处理/标签 | 筛选优先级 | 阅读队列 |
| 加工层 | 深度理解 | 苏格拉底诘问 | 回应/修正 | 对话记录 |
| 固化层 | 记忆编码 | 结构生成 | 确认映射 | Anki+图谱 |
| 复用层 | 情境唤醒 | 关联推荐 | 决策应用 | 行动方案 |

### 2. 对抗性阅读五维度

1. **证据强度**：数据来源、样本量、时效性、可复现性
2. **隐含假设**：作者默认的前提、在您的场景中是否成立
3. **选择性偏差**：忽略的反例、未被代表的利益方
4. **可操作性**：明天试点的第一步、所需资源、卡点
5. **体系冲突**：与现有项目/知识图谱的矛盾点

### 3. 概念层级三要素

- **上位概念**：更抽象的分类（如"组织决策理论"）
- **同位概念**：同一层级的并列选项（如"完全理性/有限理性/垃圾桶模型"）
- **下位概念**：具体实例和操作化定义（如"满意性原则→排课算法中的满意解"）

## 与现有项目集成

### 集成CogMem-Pro（v0.1.2+）

```python
from tools.memory_writer import ReadingMemoryWriter

writer = ReadingMemoryWriter(
    memory_dir="./cogmem/reading",
    api_endpoint="http://localhost:8000"
)

memory = writer.create_memory(
    material_title="《管理行为》第5章",
    material_type="classic",
    core_thesis="决策者因认知限制追求满意解而非最优解",
    concept_hierarchy={...},
    practice_mappings=[...],
    importance=0.85
)

writer.save(memory)
writer.sync_to_cogmem()  # 同步到远程记忆系统
```

### 离线优先模式（v0.1.3+）

技能**默认离线运行** — 无需部署 CogMem-Pro 即可完整使用：

- `save()` 始终将记忆写入本地 YAML（`./cogmem/reading/`）
- `find_related_memories()` 在本地文件上工作
- 未配置 `api_endpoint` 时 `sync_to_cogmem()` 返回 `False` 并打印中文警告
- `save()` 离线时打印 `[!] 离线模式` 横幅提示

```bash
# 检查当前模式
python -m tools.memory_writer doctor
# CogMem-Pro 健康检查
# 模式:     offline
# 端点:     (未配置)
# 已配置:   否
# 本地文件: 6 个 (cogmem\reading)
# [!] 离线模式: 记忆仅保存到本地, 不会同步到远程

# 部署 CogMem-Pro 后批量回填
python -m tools.memory_writer migrate --dry-run   # 先预览
python -m tools.memory_writer migrate             # 真正上传
```

CLI 子命令:
| 子命令 | 用途 |
|--------|------|
| `save` | 保存单条记忆（兼容旧 `--input` 调用） |
| `batch` | 批量导入目录 |
| `doctor` | 检查远程端点 + 本地记忆库健康 |
| `migrate` | 批量上传本地 YAML 到远程 CogMem-Pro |

### 集成知识图谱（五维本体）

```python
from tools.kg_mapper import KGMapper

mapper = KGMapper(endpoint="http://localhost:3030/edu-ontology")

# 自动生成本体节点和关系
mapper.insert_reading_session(
    memory=memory,
    ontology_framework="五维本体",
    dimensions=["价值", "主体", "过程"]
)

# 生成SPARQL查询验证
sparql = mapper.generate_sparql("查找与'有限理性'相关的所有教务场景应用")
```

### 集成Anki学习系统

```python
from tools.anki_generator import AnkiGenerator

gen = AnkiGenerator(deck_name="AI阅读::高等教育管理")

# 批量生成三种卡片
gen.add_concept_card(
    concept="有限理性",
    definition="决策者由于认知限制和信息不完备，追求满意解而非最优解",
    hierarchy="组织决策理论 > 理性模型 > 有限理性",
    source="西蒙《管理行为》第5章"
)

gen.add_relation_card(
    concept_a="有限理性",
    concept_b="满意性原则",
    relation="包含/实现",
    example="排课算法中，当找到满足所有硬约束的课表时停止搜索，而非遍历所有可能",
    source="西蒙《管理行为》第5章"
)

gen.add_scenario_card(
    concept="有限理性",
    scenario="教务处排课冲突调解",
    action="将目标从'最优课表'改为'各方满意的课表'，设定抱负水平阈值",
    risk="可能被质疑为'不作为'或'标准降低'",
    source="西蒙《管理行为》第5章"
)

gen.export_csv("./output/anki_import.csv")
```

## 测试

```bash
# 运行单元测试
python -m pytest tests/

# 运行特定测试
python -m pytest tests/test_socratic_reader.py -v

# 运行集成测试（需要配置API端点）
python -m pytest tests/test_integration.py --cogmem-url http://localhost:8000
```

## 贡献指南

1. **新增子技能**：在 `prompts/` 下创建新Prompt文件，并在 `SKILL.md` 路由表中注册
2. **新增Schema**：在 `schemas/` 下定义，需同步更新 `tools/` 中的验证逻辑
3. **新增工具**：在 `tools/` 下创建，需包含类型提示和docstring
4. **新增示例**：在 `examples/` 下创建，需展示完整工作流

## 路线图

- **v1.1.0**：支持PDF/EPUB自动解析、语音转录输入
- **v1.2.0**：集成梦境机制（CogMem-Pro v0.1.4+），夜间自动巩固阅读记忆
- **v1.3.0**：支持多智能体协作阅读（多位数字员工分工批判）
- **v2.0.0**：引入阅读行为分析（UBAM模块集成），个性化推荐阅读策略

## 许可证

MIT License

## 联系方式

- 项目维护：AI-Reading-Suite Team
- 问题反馈：GitHub Issues
- 讨论交流：GitHub Discussions
