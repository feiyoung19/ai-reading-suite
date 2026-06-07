"""
AI-Enhanced Reading Suite - Tools Package

提供阅读工作流的自动化工具:
- AnkiGenerator: Anki卡片生成器
- ReadingMemoryWriter: CogMem-Pro记忆写入器
- KGMapper: 知识图谱映射器
- ReadingPipeline: 完整阅读流水线

使用示例:
    from tools import AnkiGenerator, ReadingMemoryWriter

    gen = AnkiGenerator("AI阅读::高等教育管理")
    gen.add_concept_card("有限理性", "...", "...", "...")
    gen.export_csv("output.csv")
"""

__version__ = "1.0.0"
__author__ = "AI-Reading-Suite Team"

from .anki_generator import AnkiGenerator
from .memory_writer import ReadingMemoryWriter
from .kg_mapper import KGMapper
from .reading_pipeline import ReadingPipeline

__all__ = ["AnkiGenerator", "ReadingMemoryWriter", "KGMapper", "ReadingPipeline"]
