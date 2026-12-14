# 该文件用于帮助 rag_qa这个Python包, 管理包内的脚本, 方便其它包的调用.

import os, sys

# 1. 记录当前目录.
current_dir = os.path.abspath(__file__)
# print(f'current_dir: {current_dir}')        # D:\workspace\ai_30_bj\integrated_qa_system\rag_qa\__init__.py

# 2. 记录rag_qa目录 -> Milvus版的问答系统的目录.
rag_qa_path = os.path.dirname(current_dir)
# print(f'rag_qa_path: {rag_qa_path}')    # D:\workspace\ai_30_bj\integrated_qa_system\rag_qa

# 3. 添加 rag_qa_path路径到 系统路径变量中.
sys.path.insert(0, rag_qa_path)


# 4. 当前售后项目只导出实际使用的向量存储.
from .core.vector_store import VectorStore

__all__ = ["VectorStore"]
