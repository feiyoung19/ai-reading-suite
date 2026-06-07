# AGENTS.md — AI-Enhanced Reading Suite

Guide for agentic coding agents working in this Python 3.9+ Skill module for LLM
agent systems. Project converts reading material into Anki cards, knowledge-graph
nodes (SPARQL), and CogMem-Pro memory objects via prompt-driven sub-skills.

## Project Layout

```
SKILL.md / README.md       # Skill entrypoint + user docs (Chinese)
prompts/                   # Sub-skill prompts (socratic_reader, concept_mapper,
                           #   red_team_reader, reading_to_kg, hybrid_router)
schemas/                   # YAML/JSON schemas (reading_session, anki_card,
                           #   concept_hierarchy, kg_mapping)
tools/                     # Python implementation
  __init__.py              #   Re-exports AnkiGenerator, ReadingMemoryWriter,
                           #   KGMapper, ReadingPipeline
  anki_generator.py        #   CSV/JSON Anki export
  memory_writer.py         #   CogMem-Pro YAML writer + remote sync
  kg_mapper.py             #   SPARQL INSERT/SELECT generation
  reading_pipeline.py      #   End-to-end orchestrator
tests/                     # unittest-based tests
config/                    # YAML config (skill_config.yaml is gitignored;
                           #   only *.yaml.example is committed)
examples/                  # Walk-through Markdown examples
```

When adding a new sub-skill: register it in `SKILL.md` routing table, drop a
prompt under `prompts/`, define its schema under `schemas/`, and add a tool
class under `tools/` with matching `tests/test_*.py`.

## Build / Lint / Test Commands

```bash
pip install -r requirements.txt        # installs runtime + pytest + black + mypy

python -m pytest tests/                # run all tests
python -m pytest tests/test_socratic_reader.py -v          # single file
python -m pytest tests/test_concept_mapper.py::TestAnkiGeneration -v   # single class
python -m pytest tests/test_integration.py::TestReadingPipeline::test_quick_mode -v
                                       # single test method
python -m pytest tests/ --cov=tools    # with coverage (pytest-cov is installed)
python -m unittest tests.test_socratic_reader   # tests use unittest; this also works

black tools/ tests/                    # format (line length = black default 88)
mypy tools/                            # static type check
```

CLI entrypoints (also serve as smoke tests — they run a built-in demo when
invoked with **no args**):

```bash
python tools/reading_pipeline.py --material paper.pdf --mode socratic --output ./output
python tools/anki_generator.py    --input session.yaml --output cards.csv --deck "AI阅读::xxx"
python tools/memory_writer.py     --input notes.yaml --cogmem-url http://localhost:8000
python tools/kg_mapper.py         --input session.yaml --endpoint http://localhost:3030/edu-ontology
```

`memory_writer.py` supports subcommands (global flags must come **before** the
subcommand):

```bash
python tools/memory_writer.py --cogmem-url http://localhost:8000 doctor
python tools/memory_writer.py migrate --dry-run
python tools/memory_writer.py save --input notes.yaml
```

`pyproject.toml` 存在 (P2 work), 但作为 PEP 621 元数据, 不需要 `pip install -e .`;
直接 `python -m tools.<module>` 或 `python tools/<module>.py` 即可。The
`tools/__init__.py` package is imported via `from .anki_generator import ...`,
so absolute imports inside `tools/` must use that pattern.

## Code Style

- **Python**: 3.9+ syntax only; use `from typing import Dict, List, Optional, Any, Tuple`
  for type hints (project does **not** use `dict[str, ...]` PEP 585 syntax).
- **Formatter**: `black` defaults (88 cols, double quotes). Do not hand-format.
- **Type checker**: `mypy`. All public functions/methods must have type hints
  on parameters and return values (see `tools/anki_generator.py:53`).
- **Imports**: stdlib → third-party → local, blank line between groups. Local
  imports inside `tools/` use relative form (`from .memory_writer import ...`).
  Tests use `sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))`
  then plain `from anki_generator import AnkiGenerator`.
- **Naming**: `snake_case` for funcs/vars/modules, `PascalCase` for classes,
  `_leading_underscore` for private helpers. Schema/memory IDs follow
  `read-YYYYMMDD-<6hex>` and Anki GUIDs `{c,r,s,x}-<10hex>` (see
  `tools/memory_writer.py:90`, `tools/anki_generator.py:41`).
- **Docstrings**: Google-style, **written in Chinese**, with `Args:` / `Returns:`
  sections. Module docstrings include a `使用方法:` block showing the CLI form.
- **File header**: shebang `#!/usr/bin/env python3` + triple-quoted module
  docstring; `if __name__ == "__main__":` block must support both `main()` (when
  argv given) and a demo path (when argv empty) — keep this convention.
- **Strings**: prefer f-strings; YAML written with
  `yaml.dump(..., allow_unicode=True, sort_keys=False, default_flow_style=False)`;
  CSV written with `encoding='utf-8-sig'` (BOM for Excel/Anki).
- **Paths**: always `pathlib.Path`, never raw strings. Outputs go under
  `./output/` (gitignored). Create dirs with `mkdir(parents=True, exist_ok=True)`.
- **CLI**: use `argparse` with short + long flags (`--input/-i`, `--output/-o`).
  Mirror the patterns in existing `main()` blocks.

## Error Handling & Logging

- Catch narrow exceptions; `try/except Exception` is only acceptable in batch
  loops where the loop must continue (see `memory_writer.py:476`); print a
  `f"导入失败 {file}: {e}"` line and `continue`.
- For optional remote services (CogMem-Pro, SPARQL endpoint), gracefully
  degrade: print a `警告:` message and return `False`/empty rather than raising
  (`memory_writer.py:362` for sync; `save()` prints `[!] 离线模式` banner at
  line 208 when no endpoint configured).
- User-visible messages are Chinese (e.g. `"已保存:"`, `"演示模式"`,
  `"[OK]"` markers for pipeline stages). Use `[!]`/`[OK]` ASCII markers
  instead of `⚠`/`✓` to avoid GBK encoding crashes on Windows console.
- Use `print()` for pipeline progress (matches existing style); do not add
  `logging` imports unless extending the dormant `logging:` block in
  `config/skill_config.yaml`.

## Data & Config Conventions

- All schemas live in `schemas/` and are the **single source of truth** for
  field names. Memory objects must include: `memory_id`, `timestamp`,
  `memory_type`, `version`, `importance`, `forgetting_curve`, `content`,
  `embedding_context`, `relations`, `metadata` (see `memory_writer.py:47`).
- `concept_hierarchy.nodes[]` requires `id`, `name`, `type`, `level`,
  `definition`; only nodes with `status == "confirmed"` are written to KG or
  Anki — preserve this gate.
- Five-dimension ontology values are restricted to
  `["价值", "主体", "客体", "过程", "关系", "未分类"]`
  (`tests/test_concept_mapper.py:105`).
- Valid KG relations are `is_a, part_of, applies_to, contradicts, evolves_from,
  enables, restricts, similar_to, causes, requires`
  (`tests/test_concept_mapper.py:115`).
- Config files: `config/skill_config.yaml` is gitignored (may contain secrets);
  always read via the YAML helpers, never hardcode endpoints. The
  `config/skill_config.yaml.example` template is committed.
- **Never commit** `output/`, `cogmem/`, `*.log`, or generated `*.csv`/`*.json`/
  `*.yaml` outside `schemas/`, `config/`, `examples/` (see `.gitignore`).

## Offline-First Mode (CogMem-Pro)

技能默认**离线运行** — 未部署 CogMem-Pro 也不影响核心功能:

- `save()` 始终写本地 YAML (`./cogmem/reading/`), 离线时打印 `[!] 离线模式` 横幅
- `find_related_memories()` 在本地文件上工作
- `cogmem_status(probe=True)` 返回 `{mode: offline|remote|remote-unreachable,
  configured, endpoint, local_count, latency_ms, error}` 字典
- `migrate_to_remote(dry_run=True, pattern="read-*.yaml")` 批量回填工具
- CLI 子命令: `python -m tools.memory_writer {doctor|migrate|save|batch}`
- 全局标志 (`--cogmem-url` / `--api-key` / `--output`) 必须放在子命令**之前**:
  `python -m tools.memory_writer --cogmem-url X doctor`
- 测试覆盖见 `tests/test_cogmem_offline.py` (10 个测试: 离线降级 / dry-run /
  不可达端点 / 自定义 pattern)

## Testing Conventions

- Framework is `unittest` (`class TestXxx(unittest.TestCase)`), run with either
  `python -m pytest` or `python -m unittest`. New tests must follow this
  pattern, not pure pytest fixtures.
- Use `tempfile.NamedTemporaryFile` / `tempfile.mkdtemp()` + `tearDown` cleanup
  for any file output (`test_concept_mapper.py:182`, `test_integration.py:23`).
- Integration tests that touch external services (CogMem-Pro, SPARQL) must
  accept a `--cogmem-url` style flag or be skippable; the default suite must
  pass offline.
- Add Chinese assertion messages (`self.assertIn("拍1", output, "缺少拍1")`)
  for consistency.

## Agent Working Rules

1. Read `SKILL.md` and the relevant `prompts/*.md` **before** editing a tool —
   prompt contracts drive the tool's output schema.
2. When changing a schema field, update: the `schemas/` file, the producing
   tool, the consuming tool (often `reading_pipeline.py`), and the
   corresponding `tests/test_*.py`.
3. Keep all user-facing strings in Chinese; keep code identifiers in English.
4. Do not introduce new runtime dependencies without adding them to
   `requirements.txt` (commented section exists for optional deps like
   `rdflib`, `pypdf`).
5. There are no Cursor (`.cursor/rules/`, `.cursorrules`) or Copilot
   (`.github/copilot-instructions.md`) rule files in this repo as of this
   writing — if you add any, mirror their guidance here.
