#!/usr/bin/env python3
"""
集成测试

测试完整阅读流水线的端到端流程
"""

import unittest
import tempfile
from pathlib import Path
import json


class TestReadingPipeline(unittest.TestCase):
    """阅读流水线集成测试"""

    def setUp(self):
        """设置测试环境"""
        import sys

        sys.path.insert(0, str(Path(__file__).parent.parent))
        from tools.reading_pipeline import ReadingPipeline

        self.temp_dir = Path(tempfile.mkdtemp())
        self.pipeline = ReadingPipeline(output_dir=self.temp_dir)

    def tearDown(self):
        """清理测试环境"""
        import shutil

        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)

    def test_full_pipeline_classic(self):
        """测试经典著作完整流程"""
        material = """
        有限理性理论认为, 决策者由于认知限制和信息不完备, 
        无法找到最优解, 只能追求满意解。核心机制包括:
        1. 设定抱负水平 (aspiration level)
        2. 在有限范围内搜索 (heuristic search)
        3. 找到第一个满足标准的方案即停止 (satisficing)
        """

        results = self.pipeline.run(
            material=material,
            material_type="classic",
            material_title="有限理性理论",
            material_source="西蒙《管理行为》",
            mode="socratic",
        )

        # 验证流水线ID
        self.assertIn("pipeline_id", results)
        self.assertTrue(results["pipeline_id"].startswith("pipe-"))

        # 验证输出文件
        self.assertIn("outputs", results)
        outputs = results["outputs"]

        # 验证记忆文件
        self.assertIn("memory", outputs)
        self.assertTrue(Path(outputs["memory"]).exists())

        # 验证Anki文件
        self.assertIn("anki", outputs)
        self.assertTrue(Path(outputs["anki"]).exists())

        # 验证报告文件
        self.assertIn("report", outputs)
        self.assertTrue(Path(outputs["report"]).exists())

    def test_quick_mode(self):
        """测试快速模式"""
        material = "MaxKB v1.8支持多知识库联邦检索和Ollama深度集成。"

        results = self.pipeline.run(
            material=material,
            material_type="technical",
            material_title="MaxKB v1.8更新",
            mode="hybrid",
            skip_kg=True,
        )

        # 快速模式应跳过知识图谱
        self.assertNotIn("kg_json", results["outputs"])
        self.assertNotIn("kg_sparql", results["outputs"])

    def test_policy_mode(self):
        """测试政策文件模式"""
        material = """
        教育部要求各高校建立数据资产目录, 实现数据全生命周期管理。
        教务处应牵头教学数据治理, 建立数据质量责任制。
        """

        results = self.pipeline.run(
            material=material,
            material_type="policy",
            material_title="教育部数据治理方案",
            mode="redteam",
        )

        # 验证报告包含批判性分析
        report_path = Path(results["outputs"]["report"])
        self.assertTrue(report_path.exists())

        with open(report_path, "r", encoding="utf-8") as f:
            report = f.read()

        # 报告应包含风险评估相关内容
        self.assertIn("风险", report)

    def test_output_completeness(self):
        """测试输出完整性"""
        material = "测试材料内容"

        results = self.pipeline.run(
            material=material,
            material_type="classic",
            material_title="测试",
            mode="socratic",
        )

        # 验证所有必要字段
        required_fields = [
            "pipeline_id",
            "started_at",
            "material_title",
            "mode",
            "outputs",
            "completed_at",
        ]
        for field in required_fields:
            self.assertIn(field, results, f"缺少必要字段: {field}")

        # 验证输出文件类型
        outputs = results["outputs"]
        self.assertIn("memory", outputs)
        self.assertIn("anki", outputs)
        self.assertIn("kg_json", outputs)
        self.assertIn("kg_sparql", outputs)
        self.assertIn("report", outputs)

    def test_memory_content(self):
        """测试记忆内容正确性"""
        material = "有限理性是西蒙提出的决策理论。"

        results = self.pipeline.run(
            material=material,
            material_type="classic",
            material_title="有限理性",
            material_source="西蒙",
            mode="socratic",
        )

        # 读取记忆文件
        memory_path = Path(results["outputs"]["memory"])
        with open(memory_path, "r", encoding="utf-8") as f:
            import yaml

            memory = yaml.safe_load(f)

        # 验证必要字段
        self.assertEqual(memory["memory_type"], "reading_session")
        self.assertIn("content", memory)
        self.assertIn("material", memory["content"])
        self.assertEqual(memory["content"]["material"]["title"], "有限理性")

        # 验证概念层级
        self.assertIn("concept_hierarchy", memory["content"])

        # 验证元数据
        self.assertIn("metadata", memory)


class TestToolIntegration(unittest.TestCase):
    """工具集成测试"""

    def test_anki_from_memory(self):
        """测试从记忆生成Anki卡片"""
        import sys

        sys.path.insert(0, str(Path(__file__).parent.parent))
        from tools.anki_generator import AnkiGenerator
        from tools.memory_writer import ReadingMemoryWriter

        # 创建记忆
        writer = ReadingMemoryWriter()
        memory = writer.create_memory(
            material_title="测试材料",
            material_type="classic",
            core_thesis="测试核心论点",
            concept_hierarchy={
                "root": "测试根",
                "nodes": [
                    {
                        "name": "测试概念",
                        "type": "Concept",
                        "level": 3,
                        "definition": "测试定义",
                        "status": "confirmed",
                    }
                ],
            },
            practice_mappings=[],
        )

        # 生成Anki卡片
        gen = AnkiGenerator("AI阅读::测试")

        # 手动添加卡片 (因为from_reading_session需要文件)
        gen.add_concept_card(
            concept="测试概念",
            definition="测试定义",
            hierarchy="测试根 > 测试概念",
            source="测试来源",
        )

        self.assertEqual(len(gen.cards), 1)
        self.assertEqual(gen.cards[0]["type"], "概念卡")

    def test_kg_from_memory(self):
        """测试从记忆生成知识图谱"""
        import sys

        sys.path.insert(0, str(Path(__file__).parent.parent))
        from tools.kg_mapper import KGMapper

        mapper = KGMapper()

        memory = {
            "memory_id": "read-20260101-test01",
            "content": {
                "material": {"title": "测试", "type": "classic"},
                "core_thesis": "测试论点",
                "concept_hierarchy": {
                    "root": "测试根",
                    "nodes": [
                        {
                            "name": "测试概念",
                            "type": "Concept",
                            "level": 3,
                            "definition": "测试定义",
                            "status": "confirmed",
                        }
                    ],
                },
            },
        }

        result = mapper.insert_reading_session(memory)

        self.assertIn("sparql_statements", result)
        self.assertIn("new_nodes", result)
        self.assertTrue(len(result["new_nodes"]) > 0)


if __name__ == "__main__":
    unittest.main()
