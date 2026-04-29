import uiautomator2 as u2
import time
import os

d = u2.connect()  # 连接设备
prev_window = None
screenshot_dir = "./screens"

os.makedirs(screenshot_dir, exist_ok=True)

while True:
    curr = d.app_current()
    window_id = (curr.get('package'), curr.get('activity'))
    if window_id != prev_window:
        time.sleep(0.2)
        ts = int(time.time())
        path = f"{screenshot_dir}/{ts}_{curr['package']}.png"
        d.screenshot(path)
        print(f"[+] Screenshot saved: {path}")
        print(window_id)
        prev_window = window_id
