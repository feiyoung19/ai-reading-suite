#!/usr/bin/env python3
"""CogMem-Pro 离线/在线模式行为测试

验证技能在未配置 CogMem-Pro 远程端点时仍能:
1. 完整保存本地 YAML 记忆
2. 通过 cogmem_status() 报告 offline 模式
3. 通过 migrate_to_remote() 优雅跳过 (而非崩溃)
4. 端点配置后端点不可达时报告 remote-unreachable
"""

import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict

from tools.memory_writer import ReadingMemoryWriter


def _make_memory(memory_id: str = "read-20260607-abcd12") -> Dict[str, Any]:
    return {
        "memory_id": memory_id,
        "timestamp": "2026-06-07T00:00:00",
        "memory_type": "reading_session",
        "version": "1.0",
        "importance": 0.5,
        "forgetting_curve": "normal",
        "content": {"title": "测试", "thesis": "demo"},
        "embedding_context": "测试",
        "relations": [],
        "metadata": {},
    }


class TestCogmemOffline(unittest.TestCase):
    """离线模式: 未配置 API 端点时所有功能应正常降级"""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.tmp_path = Path(self.tmp)
        self.writer = ReadingMemoryWriter(memory_dir=self.tmp)

    def tearDown(self) -> None:
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_status_offline(self):
        """默认未配置端点 -> mode=offline"""
        status = self.writer.cogmem_status()
        self.assertEqual(status["mode"], "offline")
        self.assertFalse(status["configured"])
        self.assertEqual(status["endpoint"], "")
        self.assertEqual(status["local_count"], 0)
        self.assertIsNone(status["latency_ms"])
        self.assertIsNone(status["error"])

    def test_save_works_offline(self):
        """离线模式下 save() 必须成功生成 YAML 文件"""
        path = self.writer.save(_make_memory())
        self.assertTrue(path.exists())
        self.assertEqual(path.suffix, ".yaml")
        self.assertTrue(path.read_text(encoding="utf-8").startswith("memory_id:"))

    def test_local_count_reflects_files(self):
        """local_count 应反映本地 YAML 文件数"""
        self.assertEqual(self.writer.cogmem_status()["local_count"], 0)
        self.writer.save(_make_memory("read-20260607-aaaa01"))
        self.writer.save(_make_memory("read-20260607-bbbb02"))
        self.assertEqual(self.writer.cogmem_status()["local_count"], 2)

    def test_migrate_skips_when_no_endpoint(self):
        """未配置端点时 migrate_to_remote 应跳过并报告, 不抛异常"""
        self.writer.save(_make_memory())
        report = self.writer.migrate_to_remote()
        self.assertEqual(report["total"], 0)
        self.assertEqual(report["skipped"], 1)
        self.assertEqual(report["failed"], 0)
        self.assertEqual(len(report["errors"]), 1)
        self.assertIn("未配置", report["errors"][0])

    def test_sync_to_cogmem_returns_false_offline(self):
        """离线 sync_to_cogmem 应返回 False + 中文警告而非抛异常"""
        result = self.writer.sync_to_cogmem(_make_memory())
        self.assertFalse(result)


class TestCogmemRemoteReachable(unittest.TestCase):
    """配置端点时: 不实际发起网络请求, 仅报告配置状态"""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.tmp_path = Path(self.tmp)
        self.writer = ReadingMemoryWriter(
            memory_dir=self.tmp,
            api_endpoint="http://localhost:9999/nonexistent",
        )

    def tearDown(self) -> None:
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_status_remote_without_probe(self):
        """probe=False 时, 即使端点不存在也不发起网络请求"""
        status = self.writer.cogmem_status(probe=False)
        self.assertTrue(status["configured"])
        self.assertEqual(status["mode"], "remote")
        self.assertIsNone(status["latency_ms"])
        self.assertIsNone(status["error"])

    def test_status_unreachable_records_latency(self):
        """probe=True 探测不可达端点 -> remote-unreachable 且记录延迟"""
        status = self.writer.cogmem_status(probe=True)
        self.assertEqual(status["mode"], "remote-unreachable")
        self.assertIsNotNone(status["error"])
        self.assertIsNotNone(status["latency_ms"])
        self.assertGreaterEqual(status["latency_ms"], 0)


class TestCogmemMigration(unittest.TestCase):
    """migrate_to_remote 行为: dry_run 与真正上传路径"""

    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()
        self.tmp_path = Path(self.tmp)
        self.writer_offline = ReadingMemoryWriter(memory_dir=self.tmp)
        self.writer_remote = ReadingMemoryWriter(
            memory_dir=self.tmp,
            api_endpoint="http://localhost:9999/nope",
        )
        # 写入 2 条记忆
        self.writer_offline.save(_make_memory("read-20260607-111111"))
        self.writer_offline.save(_make_memory("read-20260607-222222"))

    def tearDown(self) -> None:
        import shutil

        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dry_run_does_not_post(self):
        """dry_run=True 应不发起 POST, 但仍扫描文件"""
        report = self.writer_remote.migrate_to_remote(dry_run=True)
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["uploaded"], 2)
        self.assertEqual(report["failed"], 0)

    def test_custom_pattern(self):
        """pattern 参数可过滤文件"""
        report = self.writer_remote.migrate_to_remote(
            dry_run=True, pattern="read-20260607-1*.yaml"
        )
        self.assertEqual(report["total"], 1)
        self.assertEqual(report["uploaded"], 1)

    def test_real_upload_fails_on_unreachable(self):
        """不可达端点应记录 failed 而非崩溃"""
        report = self.writer_remote.migrate_to_remote()
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["failed"], 2)
        self.assertEqual(report["uploaded"], 0)
        self.assertEqual(len(report["errors"]), 2)


if __name__ == "__main__":
    unittest.main()
