import uiautomator2 as u2
import time

d = u2.connect()

# ====== 可调参数 ======
LONG_PRESS_X = 300     # 中部偏左 X
LONG_PRESS_Y = 1200    # 中部 Y
LONG_PRESS_DURATION = 0.8  # 长按时间（秒）

CHECK_INTERVAL = 0.1   # 循环间隔
MAX_DURATION = 600      # 最长运行时间（秒，可设 None 表示无限）

start_time = time.time()

print("[INFO] 开始执行 长按 → 删除 循环")

while True:
    # ⏱ 超时保护（可选）
    if MAX_DURATION and time.time() - start_time > MAX_DURATION:
        print("[TIMEOUT] 达到最大运行时长，退出")
        break

    try:
        # 1️⃣ 长按中部偏左
        print("[ACTION] 长按目标区域")
        d.long_click(LONG_PRESS_X, LONG_PRESS_Y, LONG_PRESS_DURATION)

        time.sleep(0.2)

        # 2️⃣ 查找并点击「删除」
        # 常见删除文案：删除 / Delete
        delete_btn = d(text="删除")
        if delete_btn.exists:
            print("[ACTION] 点击删除")
            delete_btn.click()
            time.sleep(0.2)
            delete_btn.click()
        else:
            print("[WARN] 未发现删除按钮")
        

        time.sleep(CHECK_INTERVAL)

    except Exception as e:
        print(f"[EXCEPTION] {e}")
        time.sleep(1)

print("[INFO] 程序结束")
