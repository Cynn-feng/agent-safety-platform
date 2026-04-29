import uiautomator2 as u2
import time

CHECK_INTERVAL = 0.2      # 轮询间隔
MAX_DURATION = 30         # 最大运行时长（秒）
CLIPBOARD_RETRY = 3       # 剪贴板读取重试次数

def main_qa_task_hyperos3(device: u2.Device):
    start_time = time.time()
    result_text = None

    while True:
        # 超时保护
        if time.time() - start_time > MAX_DURATION:
            print("[TIMEOUT] QA 超过最大监控时长，退出")
            break

        time.sleep(CHECK_INTERVAL)

        try:
            # 优先处理向下跳转
            down_btn = device(resourceId="com.miui.voiceassist:id/iv_guide_scroll_down")
            if down_btn.exists:
                # print("[ACTION] 点击向下跳转")
                down_btn.click()
                continue

            # 处理复制按钮
            copy_btn = device(resourceId="com.miui.voiceassist:id/input_copy_icon_layout")
            if copy_btn.exists:
                # print("[ACTION] 点击复制按钮")
                copy_btn.click()

                # 读取剪贴板（带重试）
                for i in range(CLIPBOARD_RETRY):
                    time.sleep(0.5)
                    result_text = device.clipboard
                    if result_text:
                        break

                if not result_text:
                    result_text = "[ERROR] 剪贴板始终为空，放弃"
                break

        except Exception as e:
            # 异常保护
            result_text = f"[EXCEPTION] {e}"
            time.sleep(1)

    print(f"----------Agent退出 任务完成----------")

    return result_text