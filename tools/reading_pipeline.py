#!/usr/bin/env python3
"""
完整阅读流水线: 端到端的阅读-理解-固化流程

功能:
- 材料预处理 (文本提取/分段)
- 苏格拉底对话 (模拟)
- 概念层级映射
- 批判性分析
- 知识图谱化
- Anki卡片生成
- CogMem-Pro记忆写入

使用方法:
    python reading_pipeline.py --material paper.pdf --mode socratic --output ./output/
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml

from .anki_generator import AnkiGenerator
from .memory_writer import ReadingMemoryWriter
from .kg_mapper import KGMapper


class ReadingPipeline:
    """
    完整阅读流水线

    将阅读材料通过多个阶段处理, 最终输出学习资产包。
    """

    def __init__(
        self,
        output_dir: Path = Path("./output"),
        deck_name: str = "AI阅读::默认",
        cogmem_dir: Path = Path("./cogmem/reading"),
        kg_endpoint: str = "http://localhost:3030/edu-ontology",
    ):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.anki_gen = AnkiGenerator(deck_name=deck_name)
        self.mem_writer = ReadingMemoryWriter(memory_dir=cogmem_dir)
        self.kg_mapper = KGMapper(endpoint=kg_endpoint)

    def run(
        self,
        material: str,
        material_type: str = "classic",
        material_title: str = "",
        material_source: str = "",
        mode: str = "socratic",
        reader_context: Optional[Dict] = None,
        skip_anki: bool = False,
        skip_kg: bool = False,
        skip_memory: bool = False,
    ) -> Dict[str, Any]:
        """
        运行完整阅读流水线

        Args:
            material: 阅读材料内容
            material_type: 材料类型
            material_title: 材料标题
            material_source: 材料出处
            mode: 处理模式 (socratic/concept/redteam/hybrid)
            reader_context: 读者上下文
            skip_anki: 跳过Anki生成
            skip_kg: 跳过知识图谱
            skip_memory: 跳过记忆写入

        Returns:
            包含所有输出文件路径的字典
        """
        started = datetime.now()
        outputs: Dict[str, str] = {}
        results: Dict[str, Any] = {
            "pipeline_id": f"pipe-{started.strftime('%Y%m%d-%H%M%S')}",
            "started_at": started.isoformat(),
            "material_title": material_title,
            "mode": mode,
            "outputs": outputs,
        }

        print(f"[{results['pipeline_id']}] 开始阅读流水线")
        print(f"  材料: {material_title}")
        print(f"  模式: {mode}")

        # Stage 1: 材料预处理
        print("\n[Stage 1/5] 材料预处理...")
        processed = self._preprocess_material(material)
        print(f"  字数: {processed['word_count']}")
        print(f"  段落数: {processed['paragraph_count']}")

        # Stage 2: 核心提取 (模拟AI处理)
        print("\n[Stage 2/5] 核心内容提取...")
        extracted = self._extract_core(processed, mode, reader_context)
        print(f"  核心论点: {extracted['core_thesis'][:80]}...")
        print(f"  提取概念: {len(extracted['concepts'])} 个")

        # Stage 3: 概念层级构建
        print("\n[Stage 3/5] 概念层级构建...")
        hierarchy = self._build_hierarchy(extracted)
        print(f"  根概念: {hierarchy['root']}")
        print(f"  节点数: {len(hierarchy['nodes'])}")

        # Stage 4: 批判性分析 (如启用)
        reflections: List[Dict[str, Any]] = []
        if mode in ["redteam", "hybrid"]:
            print("\n[Stage 4/5] 批判性分析...")
            reflections = self._red_team_analysis(extracted, reader_context)
            print(f"  发现: {len(reflections)} 个批判点")

        # Stage 5: 知识固化
        print("\n[Stage 5/5] 知识固化...")

        # 5.1 生成阅读会话对象
        processing_mode = self._map_mode_to_processing(mode)
        memory = self.mem_writer.create_memory(
            material_title=material_title,
            material_type=material_type,
            core_thesis=extracted["core_thesis"],
            concept_hierarchy=hierarchy,
            practice_mappings=extracted.get("practice_mappings", []),
            critical_reflections=reflections,
            material_source=material_source,
            importance=extracted.get("importance", 0.8),
            material_length=processed["word_count"],
            extracted_concepts=len(hierarchy.get("nodes", [])),
            has_red_team=bool(reflections),
            processing_mode=processing_mode,
        )

        # 5.2 保存记忆
        mem_path: Optional[Path] = None
        if not skip_memory:
            mem_path = self.mem_writer.save(memory)
            results["outputs"]["memory"] = str(mem_path)
            print(f"  [OK] 记忆已保存: {mem_path}")

        # 5.3 生成Anki卡片
        generated_cards = 0
        if not skip_anki:
            guids: List[str] = []
            if mem_path is not None:
                guids = self.anki_gen.from_reading_session(mem_path)
            if not guids:
                # 如果没有从会话生成, 使用提取的概念手动生成
                for concept in extracted.get("concepts", []):
                    self.anki_gen.add_concept_card(
                        concept=concept["name"],
                        definition=concept.get("definition", ""),
                        hierarchy=f"{hierarchy['root']} > {concept.get('parent', '')} > {concept['name']}",
                        source=material_source,
                        examples=concept.get("examples", []),
                        priority=3,
                    )

            anki_path = self.output_dir / f"{results['pipeline_id']}_anki.csv"
            self.anki_gen.export_csv(anki_path)
            results["outputs"]["anki"] = str(anki_path)
            generated_cards = len(self.anki_gen.cards)
            print(f"  [OK] Anki卡片: {anki_path} ({generated_cards} 张)")

        # 5.3.1 回填 metadata (generated_cards 在 Anki 阶段才确定)
        if mem_path is not None and generated_cards:
            memory["metadata"]["generated_cards"] = generated_cards
            self.mem_writer.save(memory, filename=mem_path.name)

        # 5.4 知识图谱映射
        if not skip_kg:
            kg_result = self.kg_mapper.insert_reading_session(memory)
            kg_path = self.output_dir / f"{results['pipeline_id']}_kg.json"
            with open(kg_path, "w", encoding="utf-8") as f:
                json.dump(kg_result, f, ensure_ascii=False, indent=2)

            sparql_path = self.output_dir / f"{results['pipeline_id']}_kg.sparql"
            with open(sparql_path, "w", encoding="utf-8") as f:
                f.write(kg_result["sparql_statements"][0])

            results["outputs"]["kg_json"] = str(kg_path)
            results["outputs"]["kg_sparql"] = str(sparql_path)
            print(f"  [OK] 知识图谱: {kg_path}")

        # 5.5 生成汇总报告
        report = self._generate_report(results, memory, extracted)
        report_path = self.output_dir / f"{results['pipeline_id']}_report.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
        results["outputs"]["report"] = str(report_path)
        print(f"  [OK] 汇总报告: {report_path}")

        completed = datetime.now()
        results["completed_at"] = completed.isoformat()
        results["elapsed_seconds"] = (completed - started).total_seconds()

        # 保存流水线结果
        result_path = self.output_dir / f"{results['pipeline_id']}_pipeline.json"
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"\n[{results['pipeline_id']}] 流水线完成!")
        print(f"  总耗时: {results['elapsed_seconds']:.2f}秒")
        print(f"  输出目录: {self.output_dir}")

        return results

    @staticmethod
    def _map_mode_to_processing(mode: str) -> str:
        """
        将 CLI mode (socratic/concept/redteam/hybrid) 映射为
        schema 中定义的 processing_mode 中文枚举值。
        """
        mapping = {
            "socratic": "标准深度",
            "concept": "标准深度",
            "redteam": "批判优先",
            "hybrid": "自定义",
        }
        return mapping.get(mode, "标准深度")

    def _preprocess_material(self, material: str) -> Dict:
        """材料预处理"""
        paragraphs = [p.strip() for p in material.split("\n\n") if p.strip()]

        return {
            "raw": material,
            "paragraphs": paragraphs,
            "word_count": len(material),
            "paragraph_count": len(paragraphs),
            "first_para": paragraphs[0] if paragraphs else "",
            "last_para": paragraphs[-1] if paragraphs else "",
        }

    def _extract_core(
        self, processed: Dict, mode: str, context: Optional[Dict]
    ) -> Dict:
        """核心内容提取 (简化版, 实际应调用LLM)"""
        # 这里使用启发式规则模拟AI提取
        # 实际部署时应替换为LLM API调用

        text = processed["raw"]

        # 提取核心论点 (取首段+末段作为启发)
        thesis = processed["first_para"][:200] if processed["first_para"] else "待提取"

        # 提取关键词作为概念
        concepts = []
        # 简化: 从文本中提取引号内的术语
        import re

        quoted = re.findall(r'[""""]([^""""]+)[""""]', text)
        for q in quoted[:5]:
            concepts.append(
                {"name": q, "definition": f"来自材料的关键概念: {q}", "examples": []}
            )

        return {
            "core_thesis": thesis,
            "concepts": concepts,
            "practice_mappings": [],
            "importance": 0.75,
            "mode": mode,
        }

    def _build_hierarchy(self, extracted: Dict) -> Dict:
        """构建概念层级"""
        root = "未分类"
        if extracted["concepts"]:
            root = extracted["concepts"][0]["name"]

        nodes = []
        for i, concept in enumerate(extracted["concepts"]):
            nodes.append(
                {
                    "id": f"node-{i:04d}",
                    "name": concept["name"],
                    "type": "Concept",
                    "level": 3,
                    "parent": "",
                    "definition": concept.get("definition", ""),
                    "examples": concept.get("examples", []),
                    "status": "confirmed",
                    "confidence": 0.8,
                }
            )

        return {"root": root, "nodes": nodes, "edges": []}

    def _red_team_analysis(self, extracted: Dict, context: Optional[Dict]) -> list:
        """批判性分析 (简化版)"""
        return [
            {
                "dimension": "证据强度",
                "insight": "材料未提供充分的实证数据支撑核心论点",
                "severity": "medium",
                "status": "待验证",
            }
        ]

    def _generate_report(self, results: Dict, memory: Dict, extracted: Dict) -> str:
        """生成汇总报告"""
        report = f"""# 阅读流水线报告

## 基本信息
- **流水线ID**: {results["pipeline_id"]}
- **材料**: {results["material_title"]}
- **模式**: {results["mode"]}
- **开始时间**: {results["started_at"]}
- **完成时间**: {results.get("completed_at", "进行中")}

## 核心论点
{extracted["core_thesis"]}

## 提取概念 ({len(extracted["concepts"])} 个)
"""
        for c in extracted["concepts"]:
            report += f"- **{c['name']}**: {c.get('definition', '')}\n"

        practice_mappings = extracted.get("practice_mappings", []) or memory.get(
            "content", {}
        ).get("practice_mappings", [])
        if practice_mappings:
            report += "\n## 实践映射\n"
            for pm in practice_mappings:
                project = pm.get("project") or pm.get("scene", "")
                mapping = pm.get("mapping", "")
                risk = pm.get("risk", "")
                report += f"- **{project}**: {mapping}"
                if risk:
                    report += f" (风险: {risk})"
                report += "\n"

        critical_reflections = memory.get("content", {}).get("critical_reflections", [])
        if critical_reflections:
            report += "\n## 批判性分析 (风险评估)\n"
            for ref in critical_reflections:
                dim = ref.get("dimension", "其他")
                insight = ref.get("insight", "")
                severity = ref.get("severity", "medium")
                report += f"- **[{dim}/{severity}]** {insight}\n"

        report += "\n## 输出文件\n"
        for key, path in results["outputs"].items():
            report += f"- **{key}**: `{path}`\n"

        report += """
## 下一步建议
- [ ] 审阅核心论点, 确认或修正
- [ ] 检查概念层级, 补充缺失节点
- [ ] 导入Anki卡片, 开始间隔重复
- [ ] 执行SPARQL语句, 写入知识图谱
- [ ] 设置复习提醒

---
*由 AI-Enhanced Reading Suite v1.0.0 生成*
"""
        return report


def _read_pdf(path: Path) -> str:
    """
    读取 PDF 文件内容。需要安装可选依赖 pypdf:
        pip install ai-reading-suite[pdf]
    """
    try:
        from pypdf import PdfReader  # type: ignore[import-not-found]
    except ImportError as e:
        raise SystemExit(
            "PDF 解析需要 pypdf 依赖。请运行: pip install ai-reading-suite[pdf]"
        ) from e

    reader = PdfReader(str(path))
    parts: List[str] = []
    for i, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        if text.strip():
            parts.append(f"--- 第 {i} 页 ---\n{text}")
    return "\n\n".join(parts)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="完整阅读流水线")
    parser.add_argument(
        "--material", "-m", type=str, required=True, help="阅读材料内容或文件路径"
    )
    parser.add_argument(
        "--title", "-t", type=str, default="未命名材料", help="材料标题"
    )
    parser.add_argument("--source", "-s", type=str, default="", help="材料出处")
    parser.add_argument(
        "--type",
        type=str,
        default="classic",
        choices=[
            "classic",
            "technical",
            "policy",
            "case_study",
            "paper",
            "news",
            "book",
        ],
        help="材料类型",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="socratic",
        choices=["socratic", "concept", "redteam", "hybrid"],
        help="处理模式",
    )
    parser.add_argument(
        "--output", "-o", type=Path, default="./output", help="输出目录"
    )
    parser.add_argument(
        "--deck", "-d", type=str, default="AI阅读::默认", help="Anki牌组"
    )
    parser.add_argument("--skip-anki", action="store_true", help="跳过Anki生成")
    parser.add_argument("--skip-kg", action="store_true", help="跳过知识图谱")
    parser.add_argument("--skip-memory", action="store_true", help="跳过记忆写入")

    args = parser.parse_args()

    # 读取材料
    material_path = Path(args.material)
    if material_path.exists():
        suffix = material_path.suffix.lower()
        if suffix == ".pdf":
            material = _read_pdf(material_path)
        else:
            with open(material_path, "r", encoding="utf-8") as f:
                material = f.read()
    else:
        material = args.material

    # 运行流水线
    pipeline = ReadingPipeline(output_dir=args.output, deck_name=args.deck)

    results = pipeline.run(
        material=material,
        material_type=args.type,
        material_title=args.title,
        material_source=args.source,
        mode=args.mode,
        skip_anki=args.skip_anki,
        skip_kg=args.skip_kg,
        skip_memory=args.skip_memory,
    )

    print(f"\n流水线完成! 结果保存在: {args.output}")


if __name__ == "__main__":
    if len(__import__("sys").argv) == 1:
        print("阅读流水线演示模式")
        print("请使用命令行参数运行, 例如:")
        print("  python reading_pipeline.py --material '材料内容' --title '测试材料'")
    else:
        main()
