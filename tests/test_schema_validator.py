#!/usr/bin/env python3
"""
JSON Schema 校验器测试
"""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.schema_validator import (
    validate_memory,
    validate_or_raise,
    VALID_ONTOLOGY_DIMENSIONS,
)
from tools.memory_writer import ReadingMemoryWriter


class TestSchemaValidator(unittest.TestCase):
    """Schema 校验器单元测试"""

    def setUp(self):
        self.writer = ReadingMemoryWriter()

    def _build_minimal_memory(self, **overrides):
        """构造最小可校验的记忆对象"""
        memory = self.writer.create_memory(
            material_title="测试材料",
            material_type="classic",
            core_thesis="测试论点",
            concept_hierarchy={
                "root": "测试根",
                "nodes": [
                    {
                        "name": "测试概念",
                        "type": "Concept",
                        "level": 3,
                        "definition": "测试定义",
                        "status": "confirmed",
                        "ontology_dimension": "过程",
                    }
                ],
            },
            practice_mappings=[],
        )
        memory.update(overrides)
        return memory

    def test_valid_memory_passes(self):
        """合法记忆对象应无错误"""
        memory = self._build_minimal_memory()
        errors = validate_memory(memory)
        self.assertEqual(errors, [], f"意外错误: {errors}")

    def test_invalid_material_type(self):
        """非法 material.type 应被拒绝"""
        memory = self._build_minimal_memory()
        memory["content"]["material"]["type"] = "未知类型"
        errors = validate_memory(memory)
        self.assertTrue(any("material.type" in e for e in errors))

    def test_invalid_ontology_dimension(self):
        """非法 ontology_dimension 应被拒绝"""
        memory = self._build_minimal_memory()
        memory["content"]["concept_hierarchy"]["nodes"][0][
            "ontology_dimension"
        ] = "第六维"
        errors = validate_memory(memory)
        self.assertTrue(any("ontology_dimension" in e for e in errors))

    def test_invalid_memory_id_pattern(self):
        """非法 memory_id 格式应被拒绝"""
        memory = self._build_minimal_memory()
        memory["memory_id"] = "wrong-format"
        errors = validate_memory(memory)
        self.assertTrue(any("memory_id" in e for e in errors))

    def test_required_field_missing(self):
        """缺少必填字段应被拒绝"""
        memory = self._build_minimal_memory()
        del memory["embedding_context"]
        errors = validate_memory(memory)
        self.assertTrue(any("embedding_context" in e for e in errors))

    def test_validate_or_raise_raises(self):
        """validate_or_raise 应在错误时抛出"""
        memory = self._build_minimal_memory()
        memory["memory_id"] = "bad"
        with self.assertRaises(ValueError) as ctx:
            validate_or_raise(memory)
        self.assertIn("校验失败", str(ctx.exception))

    def test_node_status_validated(self):
        """节点 status 字段应被校验"""
        memory = self._build_minimal_memory()
        memory["content"]["concept_hierarchy"]["nodes"][0]["status"] = "未知"
        errors = validate_memory(memory)
        self.assertTrue(any("status" in e for e in errors))

    def test_critical_reflection_dimension_validated(self):
        """critical_reflection dimension 字段应被校验"""
        memory = self._build_minimal_memory()
        memory["content"]["critical_reflections"] = [
            {"dimension": "非六维度", "insight": "..."}
        ]
        errors = validate_memory(memory)
        self.assertTrue(any("dimension" in e for e in errors))

    def test_metadata_processing_mode_validated(self):
        """metadata.processing_mode 字段应被校验"""
        memory = self._build_minimal_memory()
        memory["metadata"]["processing_mode"] = "非法模式"
        errors = validate_memory(memory)
        self.assertTrue(any("processing_mode" in e for e in errors))

    def test_importance_range_validated(self):
        """importance 应在 [0, 1] 范围"""
        memory = self._build_minimal_memory()
        memory["metadata"]["ai_confidence"] = 1.5
        errors = validate_memory(memory)
        self.assertTrue(any("[0, 1]" in e for e in errors))

    def test_valid_dimensions_constant(self):
        """验证五维本体常量"""
        expected = {"价值", "主体", "客体", "过程", "关系", "未分类"}
        self.assertEqual(VALID_ONTOLOGY_DIMENSIONS, expected)


if __name__ == "__main__":
    unittest.main()
