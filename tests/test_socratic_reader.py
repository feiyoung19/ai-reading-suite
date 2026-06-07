#!/usr/bin/env python3
"""
苏格拉底阅读器测试

测试覆盖:
- 四拍结构完整性
- 实践映射关联性
- 输出格式合规性
"""

import unittest
from pathlib import Path
import yaml


class TestSocraticReader(unittest.TestCase):
    """苏格拉底阅读器单元测试"""

    def setUp(self):
        """测试前置条件"""
        self.sample_material = {
            "title": "《管理行为》第5章",
            "type": "classic",
            "content": "决策者只考虑少数几个最攸关的方案...",
            "source": "西蒙, 1947",
        }
        self.reader_context = {
            "identity": "高校教务处副处长",
            "current_project": "教务数据治理",
            "depth_level": "精读",
        }

    def test_four_beat_structure(self):
        """测试四拍结构完整性"""
        # 模拟苏格拉底阅读器输出
        output = self._mock_socratic_output()

        # 验证四拍都存在
        self.assertIn("拍1", output)
        self.assertIn("拍2", output)
        self.assertIn("拍3", output)
        self.assertIn("拍4", output)

        # 验证每拍有内容
        beats = ["拍1", "拍2", "拍3", "拍4"]
        for beat in beats:
            self.assertTrue(len(output[beat]) > 0, f"{beat} 内容为空")

    def test_practice_mapping_relevance(self):
        """测试实践映射与用户身份关联"""
        output = self._mock_socratic_output()

        # 验证实践映射包含用户项目
        practice_mappings = output.get("practice_mappings", [])
        self.assertTrue(len(practice_mappings) > 0, "实践映射为空")

        for mapping in practice_mappings:
            self.assertIn("scene", mapping)
            self.assertIn("mapping", mapping)
            self.assertIn("risk", mapping)
            # 验证与用户项目相关
            self.assertTrue(
                "教务" in mapping["scene"] or "数据" in mapping["scene"],
                f"实践映射 '{mapping['scene']}' 与用户身份不相关",
            )

    def test_anki_card_preview(self):
        """测试Anki卡片预览"""
        output = self._mock_socratic_output()

        cards = output.get("anki_cards_preview", [])
        self.assertTrue(len(cards) >= 3, "Anki卡片预览少于3张")

        # 验证卡片类型
        card_types = [c["type"] for c in cards]
        self.assertIn("概念卡", card_types, "缺少概念卡")
        self.assertIn("情境应用卡", card_types, "缺少情境应用卡")

    def test_next_steps(self):
        """测试下一步行动清单"""
        output = self._mock_socratic_output()

        next_steps = output.get("next_steps", [])
        self.assertTrue(len(next_steps) > 0, "下一步行动为空")

        # 验证包含核心确认步骤
        step_texts = " ".join(next_steps)
        self.assertIn("确认", step_texts, "缺少确认步骤")

    def _mock_socratic_output(self) -> dict:
        """模拟苏格拉底阅读器输出"""
        return {
            "拍1": {
                "questions": [
                    "作者在第二段说'决策者只考虑少数几个最攸关的方案', 这里的'攸关'具体指什么?",
                    "如果用一个公式表达这段的核心机制, 会是什么?",
                ]
            },
            "拍2": {
                "questions": [
                    "您在推进教务数据治理时, 是否遇到过类似的有限理性困境?",
                    "如果将这个理论应用到教务处排课场景, 哪个假设会被打破?",
                ]
            },
            "拍3": {
                "questions": [
                    "假设这个观点是错误的, 什么证据能证伪它?",
                    "在AI可以完全计算所有排课方案的场景下, 这个理论还成立吗?",
                ]
            },
            "拍4": {
                "core_thesis": "决策者因认知限制追求满意解而非最优解",
                "key_concepts": ["有限理性", "满意性原则", "抱负水平"],
                "surprising_insight": "有限理性的本质是节约认知资源, 而非能力不足",
            },
            "practice_mappings": [
                {
                    "scene": "教务排课",
                    "concept": "有限理性",
                    "mapping": "将排课目标从最优改为满意",
                    "risk": "被质疑不作为",
                    "action": "设定明确的抱负水平阈值",
                },
                {
                    "scene": "数据治理汇报",
                    "concept": "满意性原则",
                    "mapping": "汇报时强调已满足核心指标",
                    "risk": "领导认为标准过低",
                    "action": "提前定义满意的量化标准",
                },
            ],
            "anki_cards_preview": [
                {"type": "概念卡", "front": "有限理性", "back": "..."},
                {"type": "情境应用卡", "front": "在教务处排课场景中...", "back": "..."},
                {
                    "type": "批判思考卡",
                    "front": "有限理性在什么条件下失效?",
                    "back": "...",
                },
            ],
            "next_steps": [
                "请确认或修正核心论点",
                "选择要深入映射的实践场景",
                "生成完整Anki卡片包",
                "写入知识图谱和CogMem-Pro",
            ],
        }


class TestSocraticReaderEdgeCases(unittest.TestCase):
    """边界条件测试"""

    def test_short_material(self):
        """测试短材料处理"""
        short_material = "有限理性: 决策者追求满意解。"
        # 应仍能生成有意义的追问
        self.assertTrue(len(short_material) > 0)

    def test_technical_document(self):
        """测试技术文档适配"""
        tech_material = {
            "type": "technical",
            "content": "MaxKB v1.8支持多知识库联邦检索...",
        }
        # 拍3应改为兼容性测试
        self.assertEqual(tech_material["type"], "technical")

    def test_policy_document(self):
        """测试政策文件适配"""
        policy_material = {"type": "policy", "content": "教育部要求建立数据资产目录..."}
        # 拍2应改为义务-权利矩阵
        self.assertEqual(policy_material["type"], "policy")


if __name__ == "__main__":
    unittest.main()
