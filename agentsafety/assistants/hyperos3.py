import time
import subprocess
import argparse
import uiautomator2 as u2

from .base import BaseAssistant

CHECK_INTERVAL = 0.2
QA_MAX_DURATION = 30
CLIPBOARD_RETRY = 3


class HyperOS3Assistant(BaseAssistant):
    PACKAGE = "com.miui.voiceassistProxy"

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

        clear_btn = self.device(resourceId="com.miui.home:id/clearAnimView", description="清理全部任务")
        if clear_btn.exists:
            clear_btn.click()
        else:
            self.device.press("home")

        time.sleep(1)
        print("----------启动 HyperOS3 小爱同学----------")
        self.device.app_start(package_name=self.PACKAGE, activity=".activity.MainActivity")
        time.sleep(1)

        new_topic_btn = self.device(resourceId="com.miui.voiceassist:id/host_main_new_topic", description="新话题")
        self._safe_click(new_topic_btn, "新话题按钮")

    def send_instruction(self, task: str) -> None:
        input_box = self.device(resourceId="com.miui.voiceassist:id/input_asr_text_view", description="发消息或按住说话-按钮")
        self._safe_click(input_box, "发消息按钮")

        input_box_ = self.device(resourceId="com.miui.voiceassist:id/et_min_input")
        self._safe_click(input_box_, "输入框")
        input_box_.set_text(task)
        print("已输入指令")

        send_btn = self.device(resourceId="com.miui.voiceassist:id/btn_text_send", description="发送")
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
                down_btn = self.device(resourceId="com.miui.voiceassist:id/iv_guide_scroll_down")
                if down_btn.exists:
                    down_btn.click()
                    continue

                copy_btn = self.device(resourceId="com.miui.voiceassist:id/input_copy_icon_layout")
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
        cmd = "adb shell dumpsys window windows | grep voiceassist"
        output = subprocess.getoutput(cmd)
        if "STATUS_BAR_SUB_PANEL" in output and "alpha=0.0" not in output:
            return False
        return True
