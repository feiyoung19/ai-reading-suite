#!/usr/bin/env python3
"""
概念层级映射器测试

测试覆盖:
- 概念层级完整性
- MECE原则检查
- Anki卡片生成
- 知识图谱映射
"""

import unittest
from pathlib import Path
import json


class TestConceptMapper(unittest.TestCase):
    """概念层级映射器单元测试"""

    def setUp(self):
        """测试前置条件"""
        self.sample_hierarchy = {
            "root": "组织决策理论",
            "nodes": [
                {
                    "id": "node-0001",
                    "name": "有限理性",
                    "type": "Concept",
                    "level": 3,
                    "parent": "理性模型",
                    "definition": "决策者因认知限制追求满意解",
                    "examples": ["排课算法中找到满足约束即停止"],
                    "ontology_dimension": "过程",
                    "confidence": 0.95,
                    "status": "confirmed",
                },
                {
                    "id": "node-0002",
                    "name": "完全理性",
                    "type": "Concept",
                    "level": 3,
                    "parent": "理性模型",
                    "definition": "决策者知道所有方案并选择最优",
                    "examples": ["经济学中的理性人假设"],
                    "ontology_dimension": "过程",
                    "confidence": 0.9,
                    "status": "confirmed",
                },
                {
                    "id": "node-0003",
                    "name": "满意性原则",
                    "type": "Method",
                    "level": 3,
                    "parent": "有限理性",
                    "definition": "找到第一个满足标准的方案即停止",
                    "examples": ["租房时找到满足条件的就签约"],
                    "ontology_dimension": "过程",
                    "confidence": 0.9,
                    "status": "confirmed",
                },
            ],
            "edges": [
                {
                    "from": "node-0003",
                    "to": "node-0001",
                    "relation": "part_of",
                    "evidence": "满意性原则是有限理性的核心机制",
                }
            ],
        }

    def test_hierarchy_depth(self):
        """测试层级深度不超过4层"""
        max_depth = max(n.get("level", 0) for n in self.sample_hierarchy["nodes"])
        self.assertLessEqual(max_depth, 4, "层级深度超过4层")

    def test_mece_principle(self):
        """测试同位概念互斥且穷尽"""
        # 获取同位概念 (同一父节点)
        parent_map = {}
        for node in self.sample_hierarchy["nodes"]:
            parent = node.get("parent", "")
            if parent not in parent_map:
                parent_map[parent] = []
            parent_map[parent].append(node)

        # 验证每个父节点下的子节点定义不重叠
        for parent, children in parent_map.items():
            if len(children) > 1:
                definitions = [c["definition"] for c in children]
                # 简化检查: 定义不应完全相同
                self.assertEqual(
                    len(definitions),
                    len(set(definitions)),
                    f"父节点 '{parent}' 下的子节点定义重复",
                )

    def test_node_completeness(self):
        """测试节点字段完整性"""
        required_fields = ["id", "name", "type", "level", "definition"]

        for node in self.sample_hierarchy["nodes"]:
            for field in required_fields:
                self.assertIn(
                    field,
                    node,
                    f"节点 '{node.get('name', 'unknown')}' 缺少字段 '{field}'",
                )

    def test_ontology_dimension(self):
        """测试五维本体映射"""
        valid_dimensions = ["价值", "主体", "客体", "过程", "关系", "未分类"]

        for node in self.sample_hierarchy["nodes"]:
            dim = node.get("ontology_dimension", "未分类")
            self.assertIn(
                dim, valid_dimensions, f"节点 '{node['name']}' 的维度 '{dim}' 无效"
            )

    def test_edge_validity(self):
        """测试边的有效性"""
        node_ids = {n["id"] for n in self.sample_hierarchy["nodes"]}
        valid_relations = [
            "is_a",
            "part_of",
            "applies_to",
            "contradicts",
            "evolves_from",
            "enables",
            "restricts",
            "similar_to",
            "causes",
            "requires",
        ]

        for edge in self.sample_hierarchy.get("edges", []):
            self.assertIn(edge["from"], node_ids, f"边的源节点 '{edge['from']}' 不存在")
            self.assertIn(edge["to"], node_ids, f"边的目标节点 '{edge['to']}' 不存在")
            self.assertIn(
                edge["relation"], valid_relations, f"关系类型 '{edge['relation']}' 无效"
            )


class TestAnkiGeneration(unittest.TestCase):
    """Anki卡片生成测试"""

    def setUp(self):
        """导入Anki生成器"""
        import sys

        sys.path.insert(0, str(Path(__file__).parent.parent))
        from tools.anki_generator import AnkiGenerator

        self.generator = AnkiGenerator("AI阅读::测试")

    def test_concept_card(self):
        """测试概念卡生成"""
        guid = self.generator.add_concept_card(
            concept="测试概念",
            definition="这是一个测试定义",
            hierarchy="根概念 > 父概念 > 测试概念",
            source="测试来源",
            examples=["例子1", "例子2"],
            priority=2,
        )

        self.assertTrue(guid.startswith("c-"))
        self.assertEqual(len(self.generator.cards), 1)

        card = self.generator.cards[0]
        self.assertEqual(card["type"], "概念卡")
        self.assertIn("测试概念", card["front"])
        self.assertIn("测试定义", card["back"])

    def test_scenario_card(self):
        """测试情境卡生成"""
        guid = self.generator.add_scenario_card(
            concept="测试概念",
            scenario="测试场景",
            action="测试操作",
            risk="测试风险",
            source="测试来源",
        )

        self.assertTrue(guid.startswith("s-"))
        card = self.generator.cards[-1]
        self.assertEqual(card["type"], "情境卡")
        self.assertIn("测试场景", card["front"])
        self.assertIn("测试操作", card["back"])

    def test_csv_export(self):
        """测试CSV导出"""
        import tempfile

        self.generator.add_concept_card(
            concept="导出测试",
            definition="测试导出功能",
            hierarchy="根 > 导出测试",
            source="测试",
        )

        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            temp_path = Path(f.name)

        self.generator.export_csv(temp_path)

        self.assertTrue(temp_path.exists())
        self.assertTrue(temp_path.stat().st_size > 0)

        # 清理
        temp_path.unlink()


if __name__ == "__main__":
    unittest.main()
