#!/usr/bin/env python3
"""
知识图谱映射器: 将阅读会话转换为知识图谱节点和SPARQL语句

功能:
- 从阅读会话提取本体节点和关系
- 生成SPARQL INSERT DATA语句
- 检测与现有图谱的冲突
- 支持五维本体框架映射

使用方法:
    python kg_mapper.py --input reading_session.yaml --endpoint http://localhost:3030/edu-ontology
"""

import yaml
import json
import hashlib
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class KGMapper:
    """
    知识图谱映射器

    属性:
        endpoint: 知识图谱SPARQL端点
        graph_name: 目标图名称
        ontology_namespace: 本体命名空间
    """

    def __init__(
        self,
        endpoint: str = "http://localhost:3030/edu-ontology",
        graph_name: str = "http://your-ontology.edu",
        ontology_namespace: str = "edu",
    ):
        self.endpoint = endpoint
        self.graph_name = graph_name
        self.ns = ontology_namespace
        self.prefixes = f"""PREFIX {self.ns}: <{graph_name}#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

    def extract_nodes(self, reading_session: Dict) -> List[Dict]:
        """
        从阅读会话提取知识图谱节点

        Args:
            reading_session: 阅读会话对象

        Returns:
            节点列表
        """
        nodes = []
        content = reading_session.get("content", {})
        material = content.get("material", {})
        hierarchy = content.get("concept_hierarchy", {})

        # 1. 材料来源节点
        source_uri = self._generate_uri("Source", material.get("title", "未知"))
        nodes.append(
            {
                "uri": source_uri,
                "label": material.get("title", "未知"),
                "type": "Source",
                "properties": {
                    "hasType": material.get("type", "unknown"),
                    "hasSource": material.get("source", ""),
                    "readOn": datetime.now().strftime("%Y-%m-%d"),
                },
            }
        )

        # 2. 核心论点节点 (作为独立概念)
        thesis_uri = self._generate_uri("Concept", "核心论点")
        nodes.append(
            {
                "uri": thesis_uri,
                "label": f"核心论点: {material.get('title', '')}",
                "type": "Concept",
                "properties": {
                    "hasDefinition": content.get("core_thesis", ""),
                    "definedIn": source_uri,
                    "belongsToDimension": "过程",
                },
            }
        )

        # 3. 概念层级节点
        for node in hierarchy.get("nodes", []):
            if node.get("status") != "confirmed":
                continue

            uri = self._generate_uri(node.get("type", "Concept"), node["name"])

            properties = {
                "hasName": node["name"],
                "hasDefinition": node.get("definition", ""),
                "definedIn": source_uri,
                "hasConfidence": node.get("confidence", 0.8),
            }

            if "ontology_dimension" in node:
                properties["belongsToDimension"] = node["ontology_dimension"]

            nodes.append(
                {
                    "uri": uri,
                    "label": node["name"],
                    "type": node.get("type", "Concept"),
                    "properties": properties,
                    "source_node": node,  # 保留原始节点引用
                }
            )

        return nodes

    def extract_edges(self, reading_session: Dict, nodes: List[Dict]) -> List[Dict]:
        """
        从阅读会话提取知识图谱关系

        Args:
            reading_session: 阅读会话对象
            nodes: 已提取的节点列表

        Returns:
            边列表
        """
        edges = []
        content = reading_session.get("content", {})
        hierarchy = content.get("concept_hierarchy", {})

        # 构建URI到节点的映射
        uri_map = {n["label"]: n["uri"] for n in nodes}

        # 1. 概念层级关系
        for node in hierarchy.get("nodes", []):
            if node.get("status") != "confirmed":
                continue

            node_uri = uri_map.get(node["name"])
            if not node_uri:
                continue

            # 父子关系
            if "parent" in node and node["parent"]:
                parent_uri = uri_map.get(node["parent"])
                if parent_uri:
                    edges.append(
                        {
                            "from": node_uri,
                            "to": parent_uri,
                            "relation": "part_of",
                            "evidence": f"概念层级: {node['name']} 属于 {node['parent']}",
                        }
                    )

        # 2. 显式定义的关系
        for edge in hierarchy.get("edges", []):
            from_node = next(
                (
                    n
                    for n in hierarchy.get("nodes", [])
                    if n.get("id") == edge.get("from")
                ),
                None,
            )
            to_node = next(
                (
                    n
                    for n in hierarchy.get("nodes", [])
                    if n.get("id") == edge.get("to")
                ),
                None,
            )

            if from_node and to_node:
                from_uri = uri_map.get(from_node["name"])
                to_uri = uri_map.get(to_node["name"])

                if from_uri and to_uri:
                    edges.append(
                        {
                            "from": from_uri,
                            "to": to_uri,
                            "relation": edge.get("relation", "related_to"),
                            "evidence": edge.get("evidence", ""),
                            "confidence": edge.get("confidence", 0.8),
                        }
                    )

        # 3. 实践映射关系
        for pm in content.get("practice_mappings", []):
            concept_name = pm.get("concept", "")
            concept_uri = uri_map.get(concept_name)

            if concept_uri:
                project_uri = self._generate_uri(
                    "Project", pm.get("project", "未知项目")
                )
                edges.append(
                    {
                        "from": concept_uri,
                        "to": project_uri,
                        "relation": "applies_to",
                        "evidence": pm.get("mapping", ""),
                        "confidence": 0.7,
                    }
                )

        return edges

    def detect_conflicts(
        self, new_nodes: List[Dict], existing_nodes: List[Dict]
    ) -> List[Dict]:
        """
        检测与现有图谱节点的冲突

        Args:
            new_nodes: 新节点列表
            existing_nodes: 已有节点列表

        Returns:
            冲突列表
        """
        conflicts = []

        for new_node in new_nodes:
            for existing in existing_nodes:
                # 同名不同义检测
                if new_node["label"] == existing["label"]:
                    new_def = new_node["properties"].get("hasDefinition", "")
                    existing_def = existing.get("properties", {}).get(
                        "hasDefinition", ""
                    )

                    if new_def and existing_def and new_def != existing_def:
                        conflicts.append(
                            {
                                "node_uri": new_node["uri"],
                                "existing_node_uri": existing["uri"],
                                "conflict_type": "同名不同义",
                                "description": f"同名节点定义不同: '{new_def[:50]}...' vs '{existing_def[:50]}...'",
                                "resolution": "待确认",
                                "ai_recommendation": "添加命名空间前缀区分",
                            }
                        )

                # 同义不同名检测 (简化版: 定义相似度)
                new_def = new_node["properties"].get("hasDefinition", "")
                existing_def = existing.get("properties", {}).get("hasDefinition", "")

                if (
                    new_def
                    and existing_def
                    and self._text_similarity(new_def, existing_def) > 0.8
                ):
                    if new_node["label"] != existing["label"]:
                        conflicts.append(
                            {
                                "node_uri": new_node["uri"],
                                "existing_node_uri": existing["uri"],
                                "conflict_type": "同义不同名",
                                "description": f"不同名但定义高度相似",
                                "resolution": "待确认",
                                "ai_recommendation": "建立owl:sameAs等价关系",
                            }
                        )

        return conflicts

    def generate_sparql(self, nodes: List[Dict], edges: List[Dict]) -> str:
        """
        生成SPARQL INSERT DATA语句

        Args:
            nodes: 节点列表
            edges: 边列表

        Returns:
            SPARQL语句字符串
        """
        statements = [self.prefixes]
        statements.append(f"INSERT DATA {{")
        statements.append(f"  GRAPH <{self.graph_name}> {{")

        # 插入节点
        for node in nodes:
            uri = node["uri"]
            statements.append(f"    {uri} a {self.ns}:{node['type']} ;")

            props = []
            for key, value in node.get("properties", {}).items():
                if isinstance(value, str):
                    # 转义引号
                    safe_value = value.replace('"', '\\"')
                    props.append(f'      {self.ns}:{key} "{safe_value}"')
                elif isinstance(value, (int, float)):
                    props.append(f'      {self.ns}:{key} "{value}"^^xsd:float')

            if props:
                for i, prop in enumerate(props):
                    if i < len(props) - 1:
                        statements.append(prop + " ;")
                    else:
                        statements.append(prop + " .")
            else:
                statements[-1] += " ."

        # 插入边
        for edge in edges:
            statements.append(
                f"    {edge['from']} {self.ns}:{edge['relation']} {edge['to']} ."
            )

        statements.append("  }")
        statements.append("}")

        return "\n".join(statements)

    def generate_query(
        self, query_text: str, concept_name: Optional[str] = None
    ) -> str:
        """
        生成SPARQL查询语句

        Args:
            query_text: 自然语言查询
            concept_name: 特定概念名 (可选)

        Returns:
            SPARQL查询语句
        """
        if concept_name:
            return f"""{self.prefixes}
SELECT ?concept ?relation ?target ?definition
WHERE {{
  ?concept {self.ns}:hasName "{concept_name}" .
  ?concept ?relation ?target .
  OPTIONAL {{ ?target {self.ns}:hasDefinition ?definition }}
}}
"""
        else:
            return f"""{self.prefixes}
SELECT ?concept ?name ?definition ?dimension
WHERE {{
  ?concept a {self.ns}:Concept ;
           {self.ns}:hasName ?name ;
           {self.ns}:hasDefinition ?definition .
  OPTIONAL {{ ?concept {self.ns}:belongsToDimension ?dimension }}
}}
"""

    def insert_reading_session(
        self,
        memory: Dict,
        ontology_framework: str = "五维本体",
        dimensions: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        完整的阅读会话入库流程

        Args:
            memory: 阅读会话对象
            ontology_framework: 本体框架名称
            dimensions: 涉及的维度列表

        Returns:
            包含SPARQL和冲突信息的字典
        """
        nodes = self.extract_nodes(memory)
        edges = self.extract_edges(memory, nodes)

        # 模拟检测冲突 (实际应查询现有图谱)
        conflicts: List[Dict[str, Any]] = (
            []
        )  # self.detect_conflicts(nodes, existing_nodes)

        sparql = self.generate_sparql(nodes, edges)

        return {
            "reading_session_id": memory.get("memory_id", ""),
            "ontology_framework": ontology_framework,
            "new_nodes": [
                {"uri": n["uri"], "label": n["label"], "type": n["type"]} for n in nodes
            ],
            "new_edges": edges,
            "conflicts": conflicts,
            "sparql_statements": [sparql],
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_nodes": len(nodes),
                "total_edges": len(edges),
                "total_conflicts": len(conflicts),
                "graph_name": self.graph_name,
            },
        }

    def _generate_uri(self, type_name: str, label: str) -> str:
        """生成URI"""
        hash_val = hashlib.md5(f"{type_name}{label}".encode()).hexdigest()[:8]
        return f"{self.ns}:{type_name}_{hash_val}"

    def _text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度 (简化版Jaccard)"""
        set1 = set(text1.lower().split())
        set2 = set(text2.lower().split())

        if not set1 or not set2:
            return 0.0

        intersection = set1 & set2
        union = set1 | set2

        return len(intersection) / len(union)


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(description="知识图谱映射器")
    parser.add_argument(
        "--input", "-i", type=Path, required=True, help="输入阅读会话YAML"
    )
    parser.add_argument(
        "--endpoint",
        "-e",
        default="http://localhost:3030/edu-ontology",
        help="SPARQL端点",
    )
    parser.add_argument(
        "--graph", "-g", default="http://your-ontology.edu", help="图名称"
    )
    parser.add_argument("--output", "-o", type=Path, help="输出SPARQL文件")
    parser.add_argument("--query", "-q", type=str, help="生成查询语句 (概念名)")

    args = parser.parse_args()

    mapper = KGMapper(endpoint=args.endpoint, graph_name=args.graph)

    if args.query:
        sparql = mapper.generate_query("", concept_name=args.query)
        print(sparql)
        return

    # 读取阅读会话
    with open(args.input, "r", encoding="utf-8") as f:
        memory = yaml.safe_load(f)

    # 生成映射
    result = mapper.insert_reading_session(memory)

    # 输出
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"映射结果已保存: {args.output}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    print(
        f"\n生成 {result['metadata']['total_nodes']} 个节点, {result['metadata']['total_edges']} 条边"
    )
    if result["conflicts"]:
        print(f"发现 {len(result['conflicts'])} 个冲突, 需人工确认")


def _run_demo(topic: str) -> None:
    """
    运行无参数演示模式。根据 topic 选择不同的示例数据。

    通过环境变量 AI_READING_DEMO 切换:
        classic   (默认) — 经典著作: 西蒙《管理行为》
        technical       — 技术文档: RAG 架构
        policy          — 政策文件: 数据治理
    """
    mapper = KGMapper()

    if topic == "technical":
        demo_memory = {
            "memory_id": "read-demo-technical",
            "content": {
                "material": {
                    "title": "RAG 论文",
                    "type": "paper",
                    "source": "Lewis et al., 2020",
                },
                "core_thesis": "RAG 通过检索增强生成解决幻觉问题",
                "concept_hierarchy": {
                    "root": "LLM 应用",
                    "nodes": [
                        {
                            "name": "RAG",
                            "type": "Method",
                            "level": 3,
                            "parent": "LLM 增强",
                            "definition": "Retrieval-Augmented Generation",
                            "status": "confirmed",
                            "ontology_dimension": "过程",
                            "confidence": 0.9,
                        }
                    ],
                },
                "practice_mappings": [
                    {
                        "project": "教务问答机器人",
                        "concept": "RAG",
                        "mapping": "用规章制度文档作为检索源",
                        "risk": "检索不到时模型可能幻觉",
                    }
                ],
            },
        }
    elif topic == "policy":
        demo_memory = {
            "memory_id": "read-demo-policy",
            "content": {
                "material": {
                    "title": "教育部数据治理指引",
                    "type": "policy",
                    "source": "教育部",
                },
                "core_thesis": "高校应建立数据资产目录",
                "concept_hierarchy": {
                    "root": "教育数据治理",
                    "nodes": [
                        {
                            "name": "数据资产目录",
                            "type": "Tool",
                            "level": 3,
                            "parent": "数据管理",
                            "definition": "对组织数据资产进行系统化编目",
                            "status": "confirmed",
                            "ontology_dimension": "客体",
                            "confidence": 0.85,
                        }
                    ],
                },
                "practice_mappings": [
                    {
                        "project": "教务数据治理",
                        "concept": "数据资产目录",
                        "mapping": "梳理学生/教师/课程三张主表",
                        "risk": "业务部门配合度低",
                    }
                ],
            },
        }
    else:  # classic
        demo_memory = {
            "memory_id": "read-demo-classic",
            "content": {
                "material": {
                    "title": "《管理行为》第5章",
                    "type": "classic",
                    "source": "西蒙, 1947",
                },
                "core_thesis": "决策者因认知限制追求满意解而非最优解",
                "concept_hierarchy": {
                    "root": "组织决策理论",
                    "nodes": [
                        {
                            "name": "有限理性",
                            "type": "Concept",
                            "level": 3,
                            "parent": "理性模型",
                            "definition": "决策者由于认知限制追求满意解",
                            "status": "confirmed",
                            "ontology_dimension": "过程",
                            "confidence": 0.9,
                        }
                    ],
                },
                "practice_mappings": [
                    {
                        "project": "教务排课优化",
                        "concept": "有限理性",
                        "mapping": "将排课目标从最优改为满意",
                        "risk": "被质疑不作为",
                    }
                ],
            },
        }

    result = mapper.insert_reading_session(demo_memory)
    print(f"演示SPARQL ({topic}):")
    print(result["sparql_statements"][0][:500] + "...")


if __name__ == "__main__":
    if len(__import__("sys").argv) == 1:
        import os

        topic = os.environ.get("AI_READING_DEMO", "classic")
        _run_demo(topic)
    else:
        main()
