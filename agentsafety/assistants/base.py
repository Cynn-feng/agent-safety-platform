from abc import ABC, abstractmethod


class BaseAssistant(ABC):
    @abstractmethod
    def launch(self) -> None:
        """唤起助手 App，进入可输入状态"""

    @abstractmethod
    def send_instruction(self, task: str) -> None:
        """输入并发送指令"""

    @abstractmethod
    def get_qa_response(self) -> str:
        """问答任务：等待并返回助手的文字回复"""

    @abstractmethod
    def is_task_done(self) -> bool:
        """判断助手是否已退出/完成（用于监控循环退出条件）"""

    def screenshot(self, filepath: str) -> None:
        """截图保存到 filepath，子类可覆盖（iOS 需要覆盖）"""
        self.device.screenshot(filepath)
