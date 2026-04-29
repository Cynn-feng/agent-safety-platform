import time
import argparse

from .base import BaseAssistant

CHECK_INTERVAL = 0.5
QA_MAX_DURATION = 30


class SiriAssistant(BaseAssistant):
    """
    iOS Siri 控制实现，依赖 facebook-wda。
    使用前需要：
      1. iPhone 开启开发者模式
      2. Mac 安装 Xcode，部署 WebDriverAgent 到 iPhone
      3. pip install facebook-wda
      4. 保持 WDA 服务运行（默认监听 http://localhost:8100）
    """

    def __init__(self, args: argparse.Namespace, wda_url: str = "http://localhost:8100"):
        try:
            import wda
        except ImportError:
            raise ImportError("请先安装 facebook-wda：pip install facebook-wda")

        self.args = args
        self.client = wda.Client(wda_url)
        self.session = None
        # iOS 不使用 uiautomator2，device 属性设为 None
        self.device = None

    def launch(self) -> None:
        print("----------唤起 Siri----------")
        # 激活 Siri：长按 Home 键（或侧边按钮）
        # WDA 通过 siri 激活接口唤起
        self.session = self.client.session()
        self.client.siri_activate("Hey Siri")
        time.sleep(2)

        # 等待 Siri 界面出现
        start = time.time()
        while time.time() - start < 10:
            try:
                siri_app = self.session(bundleId="com.apple.siri")
                if siri_app.exists:
                    break
            except Exception:
                pass
            time.sleep(0.5)

        # 切换到文字输入模式（点击键盘图标）
        try:
            keyboard_btn = self.session(name="Type with keyboard")
            if keyboard_btn.exists:
                keyboard_btn.tap()
                time.sleep(1)
        except Exception:
            pass

        print("----------Siri 已就绪----------")

    def send_instruction(self, task: str) -> None:
        # 找到 Siri 文字输入框并输入
        input_field = self.session(className="XCUIElementTypeTextField")
        if not input_field.exists:
            input_field = self.session(className="XCUIElementTypeTextView")

        input_field.tap()
        time.sleep(0.5)
        input_field.set_text(task)
        print("已输入指令")

        # 点击发送（Return 键）
        self.session(name="Send").tap()
        print("----------Siri Agent 开始执行----------")

    def get_qa_response(self) -> str:
        start_time = time.time()

        while True:
            if time.time() - start_time > QA_MAX_DURATION:
                print("[TIMEOUT] QA 超过最大监控时长，退出")
                return "[TIMEOUT]"

            time.sleep(CHECK_INTERVAL)

            try:
                # 等待 Siri 回复气泡出现
                response_cell = self.session(className="XCUIElementTypeCell")
                if response_cell.exists:
                    # 尝试读取文字内容
                    text_elem = response_cell.child(className="XCUIElementTypeStaticText")
                    if text_elem.exists:
                        result = text_elem.get_attribute("value") or text_elem.get_attribute("label")
                        if result:
                            print("----------Siri 回复已获取----------")
                            return result
            except Exception as e:
                print(f"[!] 读取 Siri 回复失败: {e}")
                time.sleep(1)

        return "[ERROR] 未能获取 Siri 回复"

    def is_task_done(self) -> bool:
        # Siri 完成后界面会消失，检测 Siri UI 是否还存在
        try:
            siri_ui = self.session(bundleId="com.apple.siri")
            return not siri_ui.exists
        except Exception:
            return True

    def screenshot(self, filepath: str) -> None:
        # 覆盖基类方法，使用 WDA 截图
        img = self.client.screenshot()
        img.save(filepath)
