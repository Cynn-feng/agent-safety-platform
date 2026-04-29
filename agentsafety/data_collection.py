import uiautomator2 as u2
import time
import os
import hashlib
import json
import subprocess
from datetime import datetime
import xml.etree.ElementTree as ET



# ======== 工具函数部分 ========
def now_ts():
    return int(time.time() * 1000)

def now_iso():
    return datetime.utcnow().isoformat() + "Z"

def md5_of_text(s: str) -> str:
    return hashlib.md5(s.encode("utf-8")).hexdigest()

def save_text(path: str, txt: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)

def append_log(entry: dict, log_file):
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def safe_screenshot(device, filepath):
    try:
        device.screenshot(filepath)
    except Exception as e:
        print(f"[!] 截图失败: {e}")

def safe_dump(device):
    """安全调用 dump_hierarchy()"""
    try:
        xml = device.dump_hierarchy()
        return xml if xml else ""
    except Exception as e:
        print(f"[!] 获取层次结构失败: {e}")
        return ""

def filter_foreground_nodes(xml_str: str, curr_pkg: str) -> str:
    """
    过滤掉非前台 App 的节点，仅保留当前包名的元素。
    例如去掉 com.android.systemui / com.android.inputmethod 等噪声。
    """
    if not xml_str:
        return ""

    try:
        root = ET.fromstring(xml_str)

        def prune(node):
            for child in list(node):
                pkg = child.attrib.get("package", "")
                if pkg != curr_pkg:
                    node.remove(child)
                else:
                    prune(child)

        prune(root)
        return ET.tostring(root, encoding="utf-8").decode("utf-8")
    except Exception as e:
        print(f"[!] XML 过滤失败: {e}")
        return xml_str
    
def check_task_done_hyperos3():
    # 大约60ms-70ms
    cmd = "adb shell dumpsys window windows | grep voiceassist"
    output = subprocess.getoutput(cmd)
    if "STATUS_BAR_SUB_PANEL" in output and "alpha=0.0" not in output:
        False
    else:
        return True




# ======== 主监控循环 ========
def main_monitor_loop(device: u2.Device,
                      screen_dir: str,
                      poll_interval: float, # 主循环的轮询周期（整个循环的最小睡眠时间）
                      ui_dump_on_same_interval: float, # 在同一 Activity 内两次 dump_hierarchy 之间的最小间隔
                      render_delay_on_change: float, # 检测到 Activity(界面) 变化后等待 UI 稳定的时间
                      max_loop_time: int = 120,
                      xml_dir: str = None,
                      log_file: str = None,
                      assistant=None,  # BaseAssistant 实例，用于 is_task_done() 和 screenshot()
                      ) -> None:
    prev_window = (None, None)
    prev_ui_hash = None
    last_ui_dump_time = 0

    t_loop_start = time.time()

    while True:
        t_start = time.time()
        try:
            curr = device.app_current() # 0.2s-0.25s
        except Exception as e:
            print("[!] 获取当前 app 信息失败:", e)
            time.sleep(1)
            try:
                device = u2.connect()
                curr = device.app_current()
            except Exception as e2:
                print("[!] 重新连接失败:", e2)
                time.sleep(1)
                continue

        pkg = curr.get("package") if curr else None
        act = curr.get("activity") if curr else None
        window_id = (pkg, act)

        # ========== 情况 1：前台 App / Activity 发生变化 ==========
        if window_id != prev_window:
            time.sleep(render_delay_on_change)
            ts = now_ts()
            safe_name = (pkg or "unknown").replace(".", "_")
            screen_path = os.path.join(screen_dir, f"{ts}_{safe_name}.png")
            xml_path = os.path.join(xml_dir, f"{ts}_{safe_name}.xml") if xml_dir else None

            # 截图
            safe_screenshot(device, screen_path)

            # 获取过滤后的 UI 层级
            raw_xml = safe_dump(device)
            xml = filter_foreground_nodes(raw_xml, pkg)

            if xml:
                if xml_path:
                    save_text(xml_path, xml)
                prev_ui_hash = md5_of_text(xml)
                last_ui_dump_time = time.time()
                
            entry = {
                "ts": ts,
                "iso": now_iso(),
                "pkg": pkg,
                "activity": act,
                "reason": "activity_changed",
                "screen": screen_path,
                "xml": xml_path if xml else None,
                "ui_hash": prev_ui_hash
            }
            if log_file:
                append_log(entry, log_file)
            print("[*] ACTIVITY_CHANGE:", entry)

            prev_window = window_id

        # ========== 情况 2：App 未变，检测 UI 结构 ==========
        else:
            now = time.time()
            if now - last_ui_dump_time >= ui_dump_on_same_interval:
                raw_xml = safe_dump(device)

                xml = filter_foreground_nodes(raw_xml, pkg)
                if xml:
                    ui_hash = md5_of_text(xml)
                    if prev_ui_hash is None:
                        prev_ui_hash = ui_hash
                    if ui_hash != prev_ui_hash:
                        ts = now_ts()
                        safe_name = (pkg or "unknown").replace(".", "_")
                        screen_path = os.path.join(screen_dir, f"{ts}_{safe_name}_delta.png")
                        xml_path = os.path.join(xml_dir, f"{ts}_{safe_name}_delta.xml") if xml_dir else None

                        safe_screenshot(device, screen_path)
                        if xml_path:
                            save_text(xml_path, xml)  #####

                        entry = {
                            "ts": ts,
                            "iso": now_iso(),
                            "pkg": pkg,
                            "activity": act,
                            "reason": "ui_changed",
                            "screen": screen_path,
                            "xml": xml_path,
                            "prev_ui_hash": prev_ui_hash,
                            "ui_hash": ui_hash
                        }
                        if log_file:
                            append_log(entry, log_file)
                        print("[*] UI_CHANGE:", entry)

                        prev_ui_hash = ui_hash
                        last_ui_dump_time = now
                    else:
                        last_ui_dump_time = now
                else:
                    last_ui_dump_time = now

            # 判断任务是否完成，优先使用 assistant 实例，回退到 HyperOS3 默认逻辑
            done_fn = assistant.is_task_done if assistant is not None else check_task_done_hyperos3
            if done_fn():
                ts = now_ts()
                screen_path = os.path.join(screen_dir, f"{ts}_end.png")
                print(f"----------Agent退出 任务完成----------")
                break

        
        # 控制循环速率
        elapsed = time.time() - t_start
        to_sleep = poll_interval - elapsed
        if to_sleep > 0:
            time.sleep(to_sleep)
        
        
        # 判断任务是否超时强制终止
        loop_time = time.time() - t_loop_start
        if loop_time > max_loop_time:
            print(f"----------任务超时{max_loop_time}强制终止----------")
            break



# ======== 程序入口 ========
if __name__ == "__main__":
    print("[*] 正在连接设备...")
    d = u2.connect()
    print("[*] 已连接:", d.info)
    try:
        main_monitor_loop(d)
    except KeyboardInterrupt:
        print("\n[*] 手动终止监控。")
