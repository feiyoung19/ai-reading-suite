#!/usr/bin/env python3
"""
Anki卡片生成器: 从阅读会话生成可直接导入的CSV

支持四种卡片类型:
- 概念卡: 概念名+层级位置 -> 定义+来源
- 关系卡: 概念关系问题 -> 关系类型+例子
- 情境卡: 场景+概念 -> 操作步骤+风险点
- 批判卡: 批判问题 -> 多角度分析

使用方法:
    python anki_generator.py --input reading_session.yaml --output anki_import.csv
"""

import csv
import hashlib
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import yaml


class AnkiGenerator:
    """
    Anki卡片生成器

    属性:
        deck: 牌组名称
        cards: 卡片列表
        reading_session_id: 关联的阅读会话ID
    """

    def __init__(self, deck_name: str = "AI阅读::默认", reading_session_id: str = ""):
        self.deck = deck_name
        self.cards: List[Dict] = []
        self.reading_session_id = reading_session_id
        self.card_counter = 0

    def _generate_guid(self, content: str) -> str:
        """生成唯一GUID"""
        hash_input = f"{content}{self.reading_session_id}{datetime.now().isoformat()}"
        return hashlib.md5(hash_input.encode()).hexdigest()[:10]

    def _generate_due_date(self, priority: int) -> str:
        """根据优先级生成首次复习日期"""
        days_map = {1: 1, 2: 2, 3: 3, 4: 5, 5: 7}
        days = days_map.get(priority, 3)
        due = datetime.now() + timedelta(days=days)
        return due.strftime("%Y-%m-%d")

    def add_concept_card(
        self,
        concept: str,
        definition: str,
        hierarchy: str,
        source: str,
        examples: Optional[List[str]] = None,
        priority: int = 3,
    ) -> str:
        """添加概念卡"""
        self.card_counter += 1
        guid = f"c-{self._generate_guid(concept)}"

        front = f"<b>{concept}</b><br><small>{hierarchy}</small>"

        back_parts = [definition]
        if examples:
            back_parts.append("<br><br><b>例:</b>")
            for i, ex in enumerate(examples[:3], 1):
                back_parts.append(f"<br>{i}. {ex}")
        back_parts.append(f"<br><br><small>来源: {source}</small>")
        back = "".join(back_parts)

        tags = f"{self._extract_root(hierarchy)} 概念 {source.split('《')[0] if '《' in source else source}"

        card = {
            "guid": guid,
            "deck": self.deck,
            "front": front,
            "back": back,
            "tags": tags,
            "reading_session_id": self.reading_session_id,
            "review_priority": priority,
            "due_date": self._generate_due_date(priority),
            "type": "概念卡",
        }
        self.cards.append(card)
        return guid

    def add_relation_card(
        self,
        concept_a: str,
        concept_b: str,
        relation: str,
        example: str,
        source: str,
        priority: int = 3,
    ) -> str:
        """添加关系卡"""
        self.card_counter += 1
        guid = f"r-{self._generate_guid(f'{concept_a}{concept_b}')}"

        front = f"<b>{concept_a}</b> 与 <b>{concept_b}</b> 的关系是?"
        back = (
            f"<b>{relation}</b><br><br>例: {example}<br><small>来源: {source}</small>"
        )
        tags = f"关系 {source.split('《')[0] if '《' in source else source}"

        card = {
            "guid": guid,
            "deck": self.deck,
            "front": front,
            "back": back,
            "tags": tags,
            "reading_session_id": self.reading_session_id,
            "review_priority": priority,
            "due_date": self._generate_due_date(priority),
            "type": "关系卡",
        }
        self.cards.append(card)
        return guid

    def add_scenario_card(
        self,
        concept: str,
        scenario: str,
        action: str,
        risk: str,
        source: str,
        priority: int = 2,
    ) -> str:
        """添加情境卡"""
        self.card_counter += 1
        guid = f"s-{self._generate_guid(f'{concept}{scenario}')}"

        front = f"<b>情境应用</b><br>在<b>{scenario}</b>中, 如何运用<b>{concept}</b>?"
        back = f"<b>操作:</b> {action}<br><br><b>风险:</b> {risk}<br><small>来源: {source}</small>"
        tags = f"情境 {source.split('《')[0] if '《' in source else source}"

        card = {
            "guid": guid,
            "deck": self.deck,
            "front": front,
            "back": back,
            "tags": tags,
            "reading_session_id": self.reading_session_id,
            "review_priority": priority,
            "due_date": self._generate_due_date(priority),
            "type": "情境卡",
        }
        self.cards.append(card)
        return guid

    def add_critical_card(
        self,
        question: str,
        analysis: str,
        dimensions: List[str],
        source: str,
        priority: int = 2,
    ) -> str:
        """添加批判卡"""
        self.card_counter += 1
        guid = f"x-{self._generate_guid(question)}"

        front = f"<b>批判思考</b><br>{question}"
        dims_str = " | ".join(dimensions)
        back = f"<b>分析:</b> {analysis}<br><br><small>维度: {dims_str}<br>来源: {source}</small>"
        tags = f"批判 {source.split('《')[0] if '《' in source else source}"

        card = {
            "guid": guid,
            "deck": self.deck,
            "front": front,
            "back": back,
            "tags": tags,
            "reading_session_id": self.reading_session_id,
            "review_priority": priority,
            "due_date": self._generate_due_date(priority),
            "type": "批判卡",
        }
        self.cards.append(card)
        return guid

    def _extract_root(self, hierarchy: str) -> str:
        """从层级字符串提取根概念"""
        parts = hierarchy.split(">")
        return parts[0].strip() if parts else "未分类"

    def export_csv(self, output_path: Path) -> Path:
        """导出为Anki可导入的CSV文件"""
        fieldnames = [
            "guid",
            "deck",
            "front",
            "back",
            "tags",
            "reading_session_id",
            "review_priority",
            "due_date",
            "type",
        ]

        with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.cards)

        return output_path

    def export_json(self, output_path: Path) -> Path:
        """导出为JSON格式"""
        data = {
            "deck_name": self.deck,
            "cards": self.cards,
            "metadata": {
                "total_cards": len(self.cards),
                "concept_cards": len([c for c in self.cards if c["type"] == "概念卡"]),
                "relation_cards": len([c for c in self.cards if c["type"] == "关系卡"]),
                "scenario_cards": len([c for c in self.cards if c["type"] == "情境卡"]),
                "critical_cards": len([c for c in self.cards if c["type"] == "批判卡"]),
                "generated_at": datetime.now().isoformat(),
                "reading_session_id": self.reading_session_id,
            },
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return output_path

    def from_reading_session(self, session_path: Path) -> List[str]:
        """从阅读会话YAML自动生成卡片"""
        with open(session_path, "r", encoding="utf-8") as f:
            session = yaml.safe_load(f)

        guids = []
        content = session.get("content", {})
        material = content.get("material", {})
        source = f"{material.get('title', '未知')} {material.get('source', '')}"

        hierarchy = content.get("concept_hierarchy", {})
        nodes = hierarchy.get("nodes", [])
        root = hierarchy.get("root", "未分类")

        for node in nodes:
            if node.get("status") == "confirmed":
                parent = node.get("parent", "")
                h_path = (
                    f"{root} > {parent} > {node['name']}"
                    if parent
                    else f"{root} > {node['name']}"
                )

                guid = self.add_concept_card(
                    concept=node["name"],
                    definition=node.get("definition", ""),
                    hierarchy=h_path,
                    source=source,
                    examples=node.get("examples", []),
                    priority=3 if node.get("level") == 3 else 2,
                )
                guids.append(guid)

                pm = node.get("practice_mapping", {})
                if pm and pm.get("scenario"):
                    guid_s = self.add_scenario_card(
                        concept=node["name"],
                        scenario=pm["scenario"],
                        action=pm.get("action", "待补充"),
                        risk=pm.get("risk", "待评估"),
                        source=source,
                        priority=2,
                    )
                    guids.append(guid_s)

        edges = hierarchy.get("edges", [])
        for edge in edges:
            from_node = next((n for n in nodes if n.get("id") == edge["from"]), None)
            to_node = next((n for n in nodes if n.get("id") == edge["to"]), None)

            if from_node and to_node:
                guid = self.add_relation_card(
                    concept_a=from_node["name"],
                    concept_b=to_node["name"],
                    relation=edge["relation"],
                    example=edge.get("evidence", "详见材料"),
                    source=source,
                    priority=3,
                )
                guids.append(guid)

        reflections = content.get("critical_reflections", [])
        for ref in reflections:
            if ref.get("status") in ["待验证", "已接受"]:
                guid = self.add_critical_card(
                    question=f"{ref['dimension']}: {ref['insight'][:50]}...",
                    analysis=ref.get("insight", ""),
                    dimensions=[ref["dimension"]],
                    source=source,
                    priority=2 if ref.get("severity") == "high" else 3,
                )
                guids.append(guid)

        return guids


def _run_demo(topic: str) -> None:
    """
    运行无参数演示模式。根据 topic 选择不同的示例数据。

    通过环境变量 AI_READING_DEMO 切换:
        classic   (默认) — 经典著作: 西蒙《管理行为》
        technical       — 技术文档: AI 智能体架构
        policy          — 政策文件: 数据治理
    """
    if topic == "technical":
        gen = AnkiGenerator("AI阅读::技术")
        gen.add_concept_card(
            concept="RAG",
            definition="Retrieval-Augmented Generation: 检索增强生成, 将外部知识检索与 LLM 生成结合",
            hierarchy="LLM 应用 > 增强技术 > RAG",
            source="Lewis et al., 2020",
            examples=["客服机器人在回答前检索知识库"],
            priority=2,
        )
        gen.add_relation_card(
            concept_a="RAG",
            concept_b="向量数据库",
            relation="依赖/检索源",
            example="RAG 通过向量相似度从向量数据库召回相关文档片段",
            source="Lewis et al., 2020",
        )
        gen.add_scenario_card(
            concept="RAG",
            scenario="教务问答机器人",
            action="在生成回答前, 先从规章制度文档库检索相关条款",
            risk="检索不到时模型可能幻觉, 需设置兜底话术",
            source="Lewis et al., 2020",
        )
        gen.add_critical_card(
            question="RAG 在什么场景下不如直接微调?",
            analysis="当知识需要精确复述(如法规条款)时 RAG 优势明显; 当知识需要内化推理时微调更合适。RAG 也无法解决知识冲突与多源整合问题。",
            dimensions=["可操作性", "时效边界"],
            source="Lewis et al., 2020",
        )
    elif topic == "policy":
        gen = AnkiGenerator("AI阅读::政策")
        gen.add_concept_card(
            concept="数据资产目录",
            definition="对组织数据资产进行系统化编目、分类与可发现性管理的元数据集合",
            hierarchy="数据治理 > 数据管理 > 数据资产目录",
            source="教育部数据治理指引",
            examples=["教务系统数据目录需覆盖学生、教师、课程、成绩等核心实体"],
            priority=2,
        )
        gen.add_relation_card(
            concept_a="数据资产目录",
            concept_b="数据质量责任制",
            relation="支撑/实施",
            example="数据目录明确每张表的归口部门, 支撑数据质量责任划分",
            source="教育部数据治理指引",
        )
        gen.add_scenario_card(
            concept="数据资产目录",
            scenario="教务数据治理启动",
            action="优先梳理学生、教师、课程三张主表, 完成字段级目录编目",
            risk="工作量大, 业务部门配合度低, 建议分批推进",
            source="教育部数据治理指引",
        )
        gen.add_critical_card(
            question="数据资产目录建设的最大卡点是什么?",
            analysis="数据所有权不清导致部门推诿; 字段命名不统一导致目录可信度低; 更新机制缺失导致目录迅速过时。需配套制度与流程保障。",
            dimensions=["可操作性", "体系冲突"],
            source="教育部数据治理指引",
        )
    else:  # 默认 classic
        gen = AnkiGenerator("AI阅读::高等教育管理")
        gen.add_concept_card(
            concept="有限理性",
            definition="决策者由于认知限制和信息不完备, 追求满意解而非最优解",
            hierarchy="组织决策理论 > 理性模型 > 有限理性",
            source="西蒙《管理行为》第5章",
            examples=["排课算法中, 当找到满足所有硬约束的课表时停止搜索"],
            priority=2,
        )
        gen.add_relation_card(
            concept_a="有限理性",
            concept_b="满意性原则",
            relation="包含/实现",
            example="排课算法中, 当找到满足所有硬约束的课表时停止搜索, 而非遍历所有可能",
            source="西蒙《管理行为》第5章",
        )
        gen.add_scenario_card(
            concept="有限理性",
            scenario="教务处排课冲突调解",
            action="将目标从'最优课表'改为'各方满意的课表', 设定抱负水平阈值",
            risk="可能被质疑为'不作为'或'标准降低'",
            source="西蒙《管理行为》第5章",
        )
        gen.add_critical_card(
            question="有限理性理论在什么条件下会失效?",
            analysis="当决策问题可完全形式化且计算资源无限时; 或当决策者具备完全信息和完美计算能力时。在AI时代, 部分场景(如围棋)已突破有限理性边界, 但复杂社会决策(如教育政策)仍适用。",
            dimensions=["时效边界", "隐含假设"],
            source="西蒙《管理行为》第5章",
        )

    output = Path("./output/reading_anki_demo.csv")
    output.parent.mkdir(parents=True, exist_ok=True)
    gen.export_csv(output)
    print(f"演示文件已生成 ({topic}): {output}")
    print(f"总计: {len(gen.cards)} 张卡片")


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="Anki卡片生成器")
    parser.add_argument(
        "--input", "-i", type=Path, required=True, help="输入文件 (YAML或JSON)"
    )
    parser.add_argument("--output", "-o", type=Path, help="输出CSV文件路径")
    parser.add_argument("--deck", "-d", default="AI阅读::默认", help="Anki牌组名称")
    parser.add_argument(
        "--format", "-f", choices=["csv", "json"], default="csv", help="输出格式"
    )

    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        if args.input.suffix == ".json":
            data = json.load(f)
            session_id = data.get("memory_id", "")
        else:
            data = yaml.safe_load(f)
            session_id = data.get("memory_id", "")

    gen = AnkiGenerator(deck_name=args.deck, reading_session_id=session_id)

    if args.input.suffix in [".yaml", ".yml"]:
        guids = gen.from_reading_session(args.input)
        print(f"从阅读会话生成 {len(guids)} 张卡片")
    else:
        print("请使用YAML格式的阅读会话文件")
        return

    if not args.output:
        args.output = args.input.with_suffix(".csv")

    if args.format == "csv":
        gen.export_csv(args.output)
    else:
        gen.export_json(args.output.with_suffix(".json"))

    print(f"已导出到: {args.output}")
    print(f"总计: {len(gen.cards)} 张卡片")
    print(f"  - 概念卡: {len([c for c in gen.cards if c['type'] == '概念卡'])}")
    print(f"  - 关系卡: {len([c for c in gen.cards if c['type'] == '关系卡'])}")
    print(f"  - 情境卡: {len([c for c in gen.cards if c['type'] == '情境卡'])}")
    print(f"  - 批判卡: {len([c for c in gen.cards if c['type'] == '批判卡'])}")


if __name__ == "__main__":
    if len(__import__("sys").argv) == 1:
        import os

        topic = os.environ.get("AI_READING_DEMO", "classic")
        _run_demo(topic)
    else:
        main()
        main()
