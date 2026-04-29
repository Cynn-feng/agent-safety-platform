import time
import subprocess
import argparse
import uiautomator2 as u2

from .base import BaseAssistant

CHECK_INTERVAL = 0.2
QA_MAX_DURATION = 30
CLIPBOARD_RETRY = 3


class HuaweiAssistant(BaseAssistant):
    PACKAGE = "com.huawei.vassistant"

    def __init__(self, device: u2.Device, args: argparse.Namespace):
        self.device = device
        self.args = args

    def _safe_click(self, selector, name, timeout=5):
        if selector.wait(timeout=timeout):
            selector.click()
            print(f"已点击 {name}")
            time.sleep(1)
            return True
        print(f"[!] 未找到 {name}")
        return False

    def launch(self) -> None:
        self.device.press("home")
        time.sleep(1)
        self.device.press("recent")
        time.sleep(1)

        # 清理后台（华为用通用方式）
        clear_btn = self.device(description="关闭所有")
        if clear_btn.exists:
            clear_btn.click()
        else:
            self.device.press("home")

        time.sleep(1)
        print("----------启动华为小艺----------")
        self.device.app_start(package_name=self.PACKAGE)
        time.sleep(2)

        # 点击新对话（如有）
        new_chat = self.device(description="新建对话")
        if new_chat.exists:
            new_chat.click()
            time.sleep(1)

    def send_instruction(self, task: str) -> None:
        # 找到文字输入框
        input_box = self.device(className="android.widget.EditText")
        if not self._safe_click(input_box, "输入框"):
            # 部分版本需要先点击键盘图标切换到文字模式
            keyboard_btn = self.device(description="键盘输入")
            self._safe_click(keyboard_btn, "键盘切换按钮")
            input_box = self.device(className="android.widget.EditText")
            self._safe_click(input_box, "输入框（重试）")

        input_box.set_text(task)
        print("已输入指令")

        send_btn = self.device(description="发送")
        if not send_btn.exists:
            send_btn = self.device(resourceId=f"{self.PACKAGE}:id/send_btn")
        self._safe_click(send_btn, "发送按钮")
        print("----------Agent 开始执行----------")

    def get_qa_response(self) -> str:
        start_time = time.time()
        result_text = None

        while True:
            if time.time() - start_time > QA_MAX_DURATION:
                print("[TIMEOUT] QA 超过最大监控时长，退出")
                break

            time.sleep(CHECK_INTERVAL)

            try:
                # 等待回复出现后找复制按钮（长按消息气泡触发）
                msg_bubble = self.device(resourceId=f"{self.PACKAGE}:id/chat_content_tv")
                if msg_bubble.exists:
                    msg_bubble.long_click()
                    time.sleep(0.5)

                copy_btn = self.device(description="复制")
                if copy_btn.exists:
                    copy_btn.click()
                    for _ in range(CLIPBOARD_RETRY):
                        time.sleep(0.5)
                        result_text = self.device.clipboard
                        if result_text:
                            break
                    if not result_text:
                        result_text = "[ERROR] 剪贴板始终为空，放弃"
                    break

            except Exception as e:
                result_text = f"[EXCEPTION] {e}"
                time.sleep(1)

        print("----------Agent 退出 任务完成----------")
        return result_text

    def is_task_done(self) -> bool:
        # 检测小艺主窗口是否还在前台
        cmd = f"adb shell dumpsys window windows | grep {self.PACKAGE}"
        output = subprocess.getoutput(cmd)
        # 小艺退出后前台窗口会切换，包名消失
        return self.PACKAGE not in output
