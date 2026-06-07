#!/usr/bin/env python3
"""
CogMem-Pro 阅读记忆写入器

功能:
- 生成标准化的ReadingSession记忆对象
- 本地YAML文件保存
- 同步到CogMem-Pro远程记忆系统
- 自动关联已有记忆和知识图谱节点

使用方法:
    python memory_writer.py --input reading_notes.md --output ./cogmem/
"""

import yaml
import hashlib
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class ReadingMemoryWriter:
    """
    CogMem-Pro 阅读记忆写入器

    属性:
        memory_dir: 本地记忆文件存储目录
        api_endpoint: CogMem-Pro API端点 (可选)
        api_key: API认证密钥 (可选)
    """

    def __init__(
        self,
        memory_dir: Path = Path("./cogmem/reading"),
        api_endpoint: str = "",
        api_key: str = "",
        timeout: float = 5.0,
    ):
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.timeout = timeout

    def create_memory(
        self,
        material_title: str,
        material_type: str,
        core_thesis: str,
        concept_hierarchy: Dict,
        practice_mappings: List[Dict],
        critical_reflections: Optional[List[Dict]] = None,
        material_source: str = "",
        importance: float = 0.8,
        context_triggers: Optional[List[str]] = None,
        reading_duration: str = "",
        interaction_turns: int = 0,
        material_length: int = 0,
        extracted_concepts: int = 0,
        generated_cards: int = 0,
        has_red_team: bool = False,
        processing_mode: str = "标准深度",
    ) -> Dict[str, Any]:
        """
        生成标准化的ReadingSession记忆对象

        Args:
            material_title: 材料标题
            material_type: 材料类型 (classic/technical/policy/case_study/paper/news/book)
            core_thesis: 核心论点
            concept_hierarchy: 概念层级结构
            practice_mappings: 实践映射列表
            critical_reflections: 批判反思列表 (可选)
            material_source: 材料出处
            importance: 重要性评分 (0-1)
            context_triggers: 情境触发词列表
            reading_duration: 阅读时长 (如 "30分钟")
            interaction_turns: AI 交互轮数
            material_length: 材料字数
            extracted_concepts: 提取的概念数量
            generated_cards: 生成的 Anki 卡片数量
            has_red_team: 是否进行过对抗性分析
            processing_mode: 处理模式

        Returns:
            完整的ReadingSession记忆对象
        """
        memory_id = f"read-{datetime.now().strftime('%Y%m%d')}-{hashlib.md5(material_title.encode()).hexdigest()[:6]}"

        # 自动生成情境触发词
        if context_triggers is None:
            context_triggers = self._extract_triggers(core_thesis, concept_hierarchy)

        memory = {
            "memory_id": memory_id,
            "timestamp": datetime.now().isoformat(),
            "memory_type": "reading_session",
            "version": "1.0.0",
            "importance": importance,
            "forgetting_curve": {
                "review_at": ["+1d", "+3d", "+7d", "+30d", "+90d"],
                "context_trigger": context_triggers,
                "review_count": 0,
            },
            "content": {
                "material": {
                    "title": material_title,
                    "type": material_type,
                    "source": material_source,
                },
                "core_thesis": core_thesis,
                "concept_hierarchy": concept_hierarchy,
                "practice_mappings": practice_mappings,
                "critical_reflections": critical_reflections or [],
            },
            "embedding_context": self._generate_embedding_context(
                material_title, core_thesis, concept_hierarchy
            ),
            "relations": {
                "related_memories": [],
                "related_kg_nodes": [],
                "related_projects": [],
                "related_skills": ["ai-reading-suite/socratic_reader"],
            },
            "metadata": {
                "reading_duration": reading_duration,
                "interaction_turns": interaction_turns,
                "material_length": material_length,
                "extracted_concepts": extracted_concepts,
                "generated_cards": generated_cards,
                "has_red_team": has_red_team,
                "ai_confidence": 0.85,
                "processing_mode": processing_mode,
                "completion_status": "已完成",
            },
        }

        return memory

    def _extract_triggers(self, thesis: str, hierarchy: Dict) -> List[str]:
        """从内容提取情境触发词"""
        triggers = []

        # 基于核心论点的关键词提取 (简化实现)
        keywords = ["治理", "AI", "智能", "数据", "管理", "决策", "教学", "学生"]
        for kw in keywords:
            if kw in thesis or kw in str(hierarchy):
                triggers.append(kw)

        # 从实践映射中提取项目名
        for pm in hierarchy.get("practice_mappings", []):
            if "project" in pm:
                triggers.append(pm["project"])

        return list(set(triggers))[:10]  # 去重, 最多10个

    def _generate_embedding_context(
        self, title: str, thesis: str, hierarchy: Dict
    ) -> str:
        """生成用于向量检索的富文本摘要"""
        nodes = hierarchy.get("nodes", [])
        node_names = [n["name"] for n in nodes[:5]]

        context = f"{title}。核心论点: {thesis}。"
        if node_names:
            context += f"关键概念: {', '.join(node_names)}。"

        # 添加实践映射信息
        mappings = hierarchy.get("practice_mappings", [])
        if mappings:
            context += f"实践: {mappings[0].get('mapping', '')}。"

        return context[:500]  # 限制长度

    def save(
        self, memory: Dict, filename: Optional[str] = None, validate: bool = True
    ) -> Path:
        """
        保存为YAML文件

        Args:
            memory: 记忆对象
            filename: 自定义文件名 (可选, 默认使用memory_id)
            validate: 是否在保存前运行 schema 校验 (默认 True)

        Returns:
            保存的文件路径

        Raises:
            ValueError: 当 validate=True 且记忆对象不符合 schema 时
        """
        if validate:
            try:
                from .schema_validator import validate_or_raise
            except ImportError:
                from schema_validator import validate_or_raise  # type: ignore[no-redef,import-not-found]

            validate_or_raise(memory)

        if filename is None:
            filename = f"{memory['memory_id']}.yaml"

        filepath = self.memory_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(
                memory, f, allow_unicode=True, sort_keys=False, default_flow_style=False
            )

        if not self.api_endpoint:
            print(
                f"[!] 离线模式: 记忆已保存到 {filepath}, "
                "未配置 CogMem-Pro 端点, 不会同步到远程"
            )

        return filepath

    def cogmem_status(self, probe: bool = True) -> Dict[str, Any]:
        """
        检查 CogMem-Pro 远程服务的可用性。

        Args:
            probe: 是否主动探测远程服务 (默认 True);
                设为 False 时仅返回配置信息 (不发起网络请求)

        Returns:
            状态字典:
                - configured: bool — 是否配置了 api_endpoint
                - mode: str — "offline" | "remote" | "remote-unreachable"
                - endpoint: str — 配置的端点 URL
                - local_count: int — 本地记忆文件数量
                - local_dir: str — 本地记忆目录
                - latency_ms: Optional[float] — 远程探测延迟 (毫秒)
                - error: Optional[str] — 探测失败时的错误信息
        """
        status: Dict[str, Any] = {
            "configured": bool(self.api_endpoint),
            "endpoint": self.api_endpoint or "",
            "local_count": len(list(self.memory_dir.glob("read-*.yaml"))),
            "local_dir": str(self.memory_dir),
            "mode": "offline",
            "latency_ms": None,
            "error": None,
        }

        if not self.api_endpoint:
            return status

        if not probe:
            status["mode"] = "remote"
            return status

        try:
            import requests

            start = datetime.now()
            try:
                response = requests.get(
                    f"{self.api_endpoint}/health",
                    headers=self._auth_headers(),
                    timeout=self.timeout,
                )
                latency = (datetime.now() - start).total_seconds() * 1000
                status["latency_ms"] = round(latency, 2)

                if response.status_code == 200:
                    status["mode"] = "remote"
                else:
                    status["mode"] = "remote-unreachable"
                    status["error"] = f"HTTP {response.status_code}"
            except Exception as inner:
                latency = (datetime.now() - start).total_seconds() * 1000
                status["latency_ms"] = round(latency, 2)
                status["mode"] = "remote-unreachable"
                status["error"] = str(inner)
        except Exception as e:
            status["mode"] = "remote-unreachable"
            status["error"] = str(e)

        return status

    def _auth_headers(self) -> Dict[str, str]:
        """构造带认证的 HTTP header"""
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def migrate_to_remote(
        self,
        dry_run: bool = False,
        pattern: str = "read-*.yaml",
    ) -> Dict[str, Any]:
        """
        将本地记忆批量迁移到远程 CogMem-Pro。

        Args:
            dry_run: 仅扫描不实际上传 (默认 False)
            pattern: 文件匹配模式 (默认 "read-*.yaml")

        Returns:
            迁移报告:
                - total: int — 扫描到的文件总数
                - uploaded: int — 成功上传数
                - skipped: int — 跳过数 (缺字段/未配置端点)
                - failed: int — 失败数
                - errors: List[str] — 失败原因
        """
        report: Dict[str, Any] = {
            "total": 0,
            "uploaded": 0,
            "skipped": 0,
            "failed": 0,
            "errors": [],
        }

        files_all = list(self.memory_dir.glob(pattern))

        if not self.api_endpoint:
            report["skipped"] = len(files_all)
            report["errors"].append("未配置 CogMem-Pro API 端点, 跳过迁移")
            return report

        import requests

        files = sorted(files_all)
        report["total"] = len(files)

        for mem_file in files:
            try:
                with open(mem_file, "r", encoding="utf-8") as f:
                    memory = yaml.safe_load(f)
                if not memory or "memory_id" not in memory:
                    report["skipped"] += 1
                    continue

                if dry_run:
                    report["uploaded"] += 1
                    continue

                response = requests.post(
                    f"{self.api_endpoint}/memories",
                    headers=self._auth_headers(),
                    json=memory,
                    timeout=self.timeout,
                )
                if response.status_code in (200, 201):
                    report["uploaded"] += 1
                else:
                    report["failed"] += 1
                    report["errors"].append(
                        f"{mem_file.name}: HTTP {response.status_code}"
                    )
            except Exception as e:
                report["failed"] += 1
                report["errors"].append(f"{mem_file.name}: {e}")

        return report

    def sync_to_cogmem(self, memory: Dict) -> bool:
        """
        同步到CogMem-Pro远程记忆系统

        Args:
            memory: 记忆对象

        Returns:
            同步是否成功
        """
        if not self.api_endpoint:
            print("警告: 未配置CogMem-Pro API端点, 跳过远程同步")
            return False

        try:
            import requests

            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            response = requests.post(
                f"{self.api_endpoint}/memories",
                headers=headers,
                json=memory,
                timeout=10,
            )

            if response.status_code == 201:
                print(f"成功同步到CogMem-Pro: {memory['memory_id']}")
                return True
            else:
                print(f"同步失败: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            print(f"同步异常: {e}")
            return False

    def find_related_memories(
        self, memory: Dict, local_dir: Optional[Path] = None
    ) -> List[str]:
        """
        查找关联的已有记忆 (基于关键词匹配)

        Args:
            memory: 新记忆对象
            local_dir: 本地记忆目录 (可选)

        Returns:
            关联记忆ID列表
        """
        if local_dir is None:
            local_dir = self.memory_dir

        related = []
        triggers = memory.get("forgetting_curve", {}).get("context_trigger", [])

        for mem_file in local_dir.glob("read-*.yaml"):
            try:
                with open(mem_file, "r", encoding="utf-8") as f:
                    existing = yaml.safe_load(f)

                existing_triggers = existing.get("forgetting_curve", {}).get(
                    "context_trigger", []
                )

                # 计算触发词重叠
                overlap = set(triggers) & set(existing_triggers)
                if len(overlap) >= 2:  # 至少2个共同触发词
                    related.append(existing["memory_id"])

            except Exception:
                continue

        return related[:10]  # 最多返回10个

    def batch_import(self, input_dir: Path, pattern: str = "*.yaml") -> List[Path]:
        """
        批量导入记忆文件

        Args:
            input_dir: 输入目录
            pattern: 文件匹配模式

        Returns:
            成功导入的文件路径列表
        """
        imported = []

        for mem_file in input_dir.glob(pattern):
            try:
                with open(mem_file, "r", encoding="utf-8") as f:
                    memory = yaml.safe_load(f)

                # 验证必要字段
                if "memory_id" in memory and "memory_type" in memory:
                    saved_path = self.save(memory)
                    imported.append(saved_path)

                    # 尝试远程同步
                    self.sync_to_cogmem(memory)

            except Exception as e:
                print(f"导入失败 {mem_file}: {e}")
                continue

        return imported


def main():
    """命令行入口

    子命令:
        save     保存单条记忆 (默认行为, 兼容旧调用)
        batch    批量导入目录
        doctor   检查 CogMem-Pro 远程端点 + 本地记忆库健康
        migrate  将本地 YAML 记忆批量上传到远程 CogMem-Pro

    全局选项 (--cogmem-url / --api-key / --output) 需放在子命令之前, 例:
        memory_writer.py --cogmem-url http://x doctor
    """
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument(
        "--output", "-o", type=Path, default="./cogmem/reading", help="输出目录"
    )
    parent.add_argument("--cogmem-url", type=str, help="CogMem-Pro API端点")
    parent.add_argument("--api-key", type=str, help="API认证密钥")

    parser = argparse.ArgumentParser(description="CogMem-Pro阅读记忆写入器")
    subparsers = parser.add_subparsers(dest="command")

    # save 子命令 (兼容旧 --input 调用)
    save_p = subparsers.add_parser("save", parents=[parent], help="保存单条记忆")
    save_p.add_argument("--input", "-i", type=Path, required=True, help="输入文件")

    # batch 子命令
    batch_p = subparsers.add_parser("batch", parents=[parent], help="批量导入目录")
    batch_p.add_argument("dir", type=Path, help="输入目录")

    # doctor 子命令
    doctor_p = subparsers.add_parser(
        "doctor", parents=[parent], help="检查 CogMem-Pro 远程端点 + 本地记忆库"
    )
    doctor_p.add_argument(
        "--no-probe", action="store_true", help="不发起网络请求, 仅检查配置"
    )

    # migrate 子命令
    migrate_p = subparsers.add_parser(
        "migrate", parents=[parent], help="批量上传本地 YAML 到远程 CogMem-Pro"
    )
    migrate_p.add_argument("--dry-run", action="store_true", help="仅扫描不实际上传")
    migrate_p.add_argument(
        "--pattern", default="read-*.yaml", help="文件匹配模式 (默认 read-*.yaml)"
    )

    args = parser.parse_args()

    writer = ReadingMemoryWriter(
        memory_dir=args.output,
        api_endpoint=args.cogmem_url or "",
        api_key=args.api_key or "",
    )

    if args.command == "doctor":
        status = writer.cogmem_status(probe=not args.no_probe)
        print("=" * 50)
        print("CogMem-Pro 健康检查")
        print("=" * 50)
        print(f"模式:     {status['mode']}")
        print(f"端点:     {status['endpoint'] or '(未配置)'}")
        print(f"已配置:   {'是' if status['configured'] else '否'}")
        print(f"本地文件: {status['local_count']} 个 ({status['local_dir']})")
        if status["latency_ms"] is not None:
            print(f"探测延迟: {status['latency_ms']} ms")
        if status["error"]:
            print(f"错误:     {status['error']}")
        print("=" * 50)
        if status["mode"] == "offline":
            print("[!] 离线模式: 记忆仅保存到本地, 不会同步到远程")
        elif status["mode"] == "remote-unreachable":
            print("[!] 远程不可达: 检查网络/端点/防火墙")
        else:
            print("[OK] 远程 CogMem-Pro 可用")
    elif args.command == "migrate":
        report = writer.migrate_to_remote(dry_run=args.dry_run, pattern=args.pattern)
        print("=" * 50)
        print("记忆迁移报告")
        print("=" * 50)
        print(f"扫描:     {report['total']}")
        print(f"已上传:   {report['uploaded']}")
        print(f"已跳过:   {report['skipped']}")
        print(f"失败:     {report['failed']}")
        if report["errors"]:
            print("错误详情:")
            for e in report["errors"][:10]:
                print(f"  - {e}")
            if len(report["errors"]) > 10:
                print(f"  ... 还有 {len(report['errors']) - 10} 条")
        if args.dry_run:
            print("(dry-run 模式: 未实际上传)")
    elif args.command == "batch":
        imported = writer.batch_import(args.dir)
        print(f"批量导入完成: {len(imported)} 个文件")
        for p in imported:
            print(f"  - {p}")
    elif args.command == "save":
        # 从输入文件解析 (简化版, 实际应支持多种格式)
        with open(args.input, "r", encoding="utf-8") as f:
            if args.input.suffix == ".json":
                data = json.load(f)
            else:
                data = yaml.safe_load(f)

        if "memory_id" in data:
            memory = data
        else:
            memory = writer.create_memory(
                material_title=data.get("title", "未命名"),
                material_type=data.get("type", "classic"),
                core_thesis=data.get("thesis", ""),
                concept_hierarchy=data.get("concepts", {}),
                practice_mappings=data.get("mappings", []),
            )

        saved = writer.save(memory)
        print(f"已保存: {saved}")

        if args.cogmem_url:
            writer.sync_to_cogmem(memory)
    else:
        parser.print_help()


def _run_demo(topic: str) -> None:
    """
    运行无参数演示模式。根据 topic 选择不同的示例数据。

    通过环境变量 AI_READING_DEMO 切换:
        classic   (默认) — 经典著作: 西蒙《管理行为》
        technical       — 技术文档: RAG 架构
        policy          — 政策文件: 数据治理
    """
    writer = ReadingMemoryWriter()

    if topic == "technical":
        material_title = "Lewis et al., RAG 论文 (2020)"
        material_type = "paper"
        core_thesis = (
            "RAG 通过将外部知识检索与 LLM 生成结合, 解决模型幻觉与知识过时问题"
        )
        hierarchy = {
            "root": "LLM 应用",
            "nodes": [
                {
                    "id": "c-001",
                    "name": "RAG",
                    "type": "Method",
                    "level": 3,
                    "parent": "LLM 增强",
                    "definition": "Retrieval-Augmented Generation",
                }
            ],
            "metadata": {"source": "Lewis et al., 2020"},
        }
        practice_mappings = [
            {
                "project": "教务问答机器人",
                "concept": "RAG",
                "mapping": "用规章制度文档作为检索源",
                "risk": "检索不到时模型可能幻觉",
            }
        ]
        importance = 0.80
    elif topic == "policy":
        material_title = "教育部数据治理指引"
        material_type = "policy"
        core_thesis = "高校应建立数据资产目录, 实施数据全生命周期管理与质量责任制"
        hierarchy = {
            "root": "教育数据治理",
            "nodes": [
                {
                    "id": "c-001",
                    "name": "数据资产目录",
                    "type": "Tool",
                    "level": 3,
                    "parent": "数据管理",
                    "definition": "对组织数据资产进行系统化编目",
                }
            ],
            "metadata": {"source": "教育部, 2023"},
        }
        practice_mappings = [
            {
                "project": "教务数据治理",
                "concept": "数据资产目录",
                "mapping": "梳理学生/教师/课程三张主表",
                "risk": "业务部门配合度低",
            }
        ]
        importance = 0.85
    else:  # classic
        material_title = "《管理行为》第5章: 有限理性"
        material_type = "classic"
        core_thesis = "决策者因认知限制追求满意解而非最优解"
        hierarchy = {
            "root": "组织决策理论",
            "nodes": [
                {
                    "id": "c-001",
                    "name": "有限理性",
                    "type": "Theory",
                    "level": 3,
                    "parent": "理性模型",
                    "definition": "决策者受认知与时间限制, 寻求满意解而非最优解",
                }
            ],
            "metadata": {"source": "Simon, 1947"},
        }
        practice_mappings = [
            {
                "project": "教务排课优化",
                "concept": "有限理性",
                "mapping": "将排课目标从最优改为满意",
                "risk": "被质疑不作为",
            }
        ]
        importance = 0.85

    memory = writer.create_memory(
        material_title=material_title,
        material_type=material_type,
        core_thesis=core_thesis,
        concept_hierarchy=hierarchy,
        practice_mappings=practice_mappings,
        importance=importance,
    )

    path = writer.save(memory)
    print(f"演示记忆已保存 ({topic}): {path}")

    related = writer.find_related_memories(memory)
    print(f"找到 {len(related)} 个关联记忆")


if __name__ == "__main__":
    if len(__import__("sys").argv) == 1:
        import os

        topic = os.environ.get("AI_READING_DEMO", "classic")
        _run_demo(topic)
    else:
        main()
