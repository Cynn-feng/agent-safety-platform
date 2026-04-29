# context_manager.py
# 功能：
# 1. 管理任务上下文（输入、输出、中间状态）
# 2. 支持持久化缓存（保存到项目根目录的 cache/ 文件夹）
# 3. 提供缓存加载、更新、重置等接口

import os
import json
from datetime import datetime


class ContextManager:
    def __init__(self, cache_dir: str = "./cache"):
        """
        初始化上下文管理器。
        自动创建 cache/ 目录用于保存上下文文件。
        """
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.context = {}
        print(f"[ContextManager] 缓存目录: {os.path.abspath(cache_dir)}")

    def init_context(self, task_id: str):
        """初始化新任务上下文"""
        self.context = {
            "task_id": task_id,
            "created_at": datetime.now().isoformat(),
            "inputs": {}, # inputs 在这里初始化，后续在 update 中会填入 task, image_paths, ocr_text
            # "ocr_text": "", # === 修改点：删除这里的顶层 key，因为它已经移到 inputs 里了 ===
            #"model_output": "",
            "evaluation": {}
        }
        print(f"[ContextManager] 初始化任务上下文: {task_id}")

    def update(self, key: str, value):
        """更新上下文中的字段"""
        self.context[key] = value
        print(f"[ContextManager] 更新字段: {key}")

    def get(self, key: str, default=None):
        """读取上下文字段"""
        return self.context.get(key, default)

    def save_cache(self):
        """保存当前上下文到缓存文件"""
        task_id = self.context.get("task_id", "unknown")
        path = os.path.join(self.cache_dir, f"{task_id}.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.context, f, ensure_ascii=False, indent=2)
            print(f"[ContextManager] 缓存已保存: {path}")
        except Exception as e:
            print(f"[ContextManager] 保存缓存失败: {e}")

    def load_cache(self, task_id: str) -> bool:
        """从缓存目录中加载任务上下文"""
        path = os.path.join(self.cache_dir, f"{task_id}.json")
        if not os.path.exists(path):
            print(f"[ContextManager] 未找到缓存文件: {path}")
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                self.context = json.load(f)
            print(f"[ContextManager] 成功加载缓存: {task_id}")
            return True
        except Exception as e:
            print(f"[ContextManager] 读取缓存失败: {e}")
            return False

    def reset(self):
        """清空当前上下文"""
        self.context = {}
        print("[ContextManager] 上下文已重置")