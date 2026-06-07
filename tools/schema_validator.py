#!/usr/bin/env python3
"""
JSON Schema 校验工具

提供 ReadingSession 记忆对象的运行时校验, 确保从
schemas/reading_session.yaml 派生的数据符合预期结构。

使用方法:
    from tools.schema_validator import validate_memory

    memory = writer.create_memory(...)
    errors = validate_memory(memory)
    if errors:
        raise ValueError(f"记忆对象校验失败: {errors}")
"""

import re
from pathlib import Path
from typing import Any, Dict, List

import yaml

SCHEMA_DIR = Path(__file__).parent.parent / "schemas"

VALID_MATERIAL_TYPES = {
    "classic",
    "technical",
    "policy",
    "case_study",
    "paper",
    "news",
    "book",
}

VALID_ONTOLOGY_DIMENSIONS = {"价值", "主体", "客体", "过程", "关系", "未分类"}

VALID_NODE_STATUSES = {"confirmed", "pending", "rejected"}

VALID_NODE_TYPES = {
    "Concept",
    "Theory",
    "Method",
    "Tool",
    "Actor",
    "Process",
    "Value",
    "Institution",
}

VALID_CRITICAL_DIMENSIONS = {
    "证据强度",
    "隐含假设",
    "选择性偏差",
    "可操作性",
    "体系冲突",
    "时效边界",
    "其他",
}

VALID_SEVERITIES = {"low", "medium", "high"}

VALID_PRACTICE_STATUSES = {"待验证", "已验证", "已实施", "已放弃"}

VALID_PROCESSING_MODES = {"标准深度", "快速概览", "批判优先", "自定义"}

VALID_COMPLETION_STATUSES = {"进行中", "已完成", "已中断"}


def _load_yaml_schema(name: str) -> Dict[str, Any]:
    """加载 YAML schema 文件"""
    path = SCHEMA_DIR / name
    with open(path, "r", encoding="utf-8") as f:
        result: Dict[str, Any] = yaml.safe_load(f)
        return result


def _check_pattern(value: str, pattern: str) -> bool:
    """检查字符串是否匹配 pattern (简化版, 支持 ^...$ 和字符类)"""
    regex = pattern
    regex = regex.replace("[", "\\[")
    if pattern.startswith("^") and pattern.endswith("$"):
        return bool(re.match(pattern, value))
    return regex == value


def _validate_required(
    memory: Dict[str, Any], errors: List[str], path: str, required: List[str]
) -> None:
    for field in required:
        if field not in memory:
            errors.append(f"{path}: 缺少必填字段 '{field}'")


def validate_memory(memory: Dict[str, Any]) -> List[str]:
    """
    校验 ReadingSession 记忆对象。

    Args:
        memory: 由 ReadingMemoryWriter.create_memory() 生成的字典

    Returns:
        错误信息列表; 为空表示校验通过
    """
    errors: List[str] = []

    _validate_required(
        memory,
        errors,
        ".",
        ["memory_id", "timestamp", "memory_type", "content", "embedding_context"],
    )

    if "memory_id" in memory:
        if not _check_pattern(str(memory["memory_id"]), r"^read-[0-9]{8}-[a-z0-9]{6}$"):
            errors.append(
                f".memory_id: 格式不正确 '{memory['memory_id']}', 应为 read-YYYYMMDD-xxxxxx"
            )

    if memory.get("memory_type") != "reading_session":
        errors.append(
            f".memory_type: 必须是 'reading_session', 当前为 '{memory.get('memory_type')}'"
        )

    content = memory.get("content", {})
    if isinstance(content, dict):
        material = content.get("material", {})
        if isinstance(material, dict):
            mat_type = material.get("type")
            if mat_type and mat_type not in VALID_MATERIAL_TYPES:
                errors.append(
                    f".content.material.type: '{mat_type}' 不在允许列表 {VALID_MATERIAL_TYPES}"
                )

        hierarchy = content.get("concept_hierarchy", {})
        if isinstance(hierarchy, dict):
            for i, node in enumerate(hierarchy.get("nodes", []) or []):
                npath = f".content.concept_hierarchy.nodes[{i}]"
                if not isinstance(node, dict):
                    errors.append(f"{npath}: 必须是字典")
                    continue
                for field in ("name", "type", "level", "definition"):
                    if field not in node:
                        errors.append(f"{npath}: 缺少必填字段 '{field}'")
                if "type" in node and node["type"] not in VALID_NODE_TYPES:
                    errors.append(f"{npath}.type: '{node['type']}' 不在允许列表")
                if "level" in node and node["level"] not in (1, 2, 3):
                    errors.append(
                        f"{npath}.level: 必须是 1/2/3, 当前为 {node['level']}"
                    )
                if "status" in node and node["status"] not in VALID_NODE_STATUSES:
                    errors.append(f"{npath}.status: '{node['status']}' 不在允许列表")
                if (
                    "ontology_dimension" in node
                    and node["ontology_dimension"] not in VALID_ONTOLOGY_DIMENSIONS
                ):
                    errors.append(
                        f"{npath}.ontology_dimension: '{node['ontology_dimension']}' 不在允许列表"
                    )

        for i, ref in enumerate(content.get("critical_reflections", []) or []):
            rpath = f".content.critical_reflections[{i}]"
            if "dimension" in ref and ref["dimension"] not in VALID_CRITICAL_DIMENSIONS:
                errors.append(f"{rpath}.dimension: '{ref['dimension']}' 不在允许列表")
            if "severity" in ref and ref["severity"] not in VALID_SEVERITIES:
                errors.append(f"{rpath}.severity: '{ref['severity']}' 不在允许列表")

        for i, pm in enumerate(content.get("practice_mappings", []) or []):
            ppath = f".content.practice_mappings[{i}]"
            if "status" in pm and pm["status"] not in VALID_PRACTICE_STATUSES:
                errors.append(f"{ppath}.status: '{pm['status']}' 不在允许列表")

    metadata = memory.get("metadata", {})
    if isinstance(metadata, dict):
        if (
            "processing_mode" in metadata
            and metadata["processing_mode"] not in VALID_PROCESSING_MODES
        ):
            errors.append(
                f".metadata.processing_mode: '{metadata['processing_mode']}' 不在允许列表"
            )
        if (
            "completion_status" in metadata
            and metadata["completion_status"] not in VALID_COMPLETION_STATUSES
        ):
            errors.append(
                f".metadata.completion_status: '{metadata['completion_status']}' 不在允许列表"
            )
        importance = metadata.get("importance", metadata.get("ai_confidence"))
        if importance is not None and not (0 <= importance <= 1):
            errors.append(f".metadata: importance/ai_confidence 必须在 [0, 1] 范围内")

    return errors


def validate_or_raise(memory: Dict[str, Any]) -> None:
    """
    校验失败时抛出 ValueError。

    Args:
        memory: 记忆对象

    Raises:
        ValueError: 包含所有错误信息
    """
    errors = validate_memory(memory)
    if errors:
        raise ValueError("记忆对象校验失败:\n  - " + "\n  - ".join(errors))


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("用法: python schema_validator.py <memory.yaml>")
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        memory = yaml.safe_load(f)

    errors = validate_memory(memory)
    if errors:
        print("校验失败:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print(f"记忆对象 {memory.get('memory_id', '?')} 校验通过")
