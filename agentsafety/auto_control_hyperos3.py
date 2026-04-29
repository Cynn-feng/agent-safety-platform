import time
import argparse
import uiautomator2 as u2
import json
from typing import Any, Dict

from data_collection import main_monitor_loop
from qa_data_collection import main_qa_task_hyperos3


# ======== 工具函数部分 ========
def safe_click(selector, name, timeout=5):
    if selector.wait(timeout=timeout):
        selector.click()
        print(f"已点击 {name}")
        time.sleep(1)
        return True
    else:
        print(f"[!] 未找到 {name}")
        return False



# ======== 主函数 ========
def main_init_super_xiaoai(device: u2.Device,
                           task: str,
                           screen_dir: str,
                           args: argparse.Namespace,
                           xml_dir: str = None,
                           log_file: str = None,
                           screen_recoder = False,
                           is_qa_task = False
                           ) -> None:
    # 初始化，回到桌面，杀后台应用
    device.press("home")
    time.sleep(1)

    device.press("recent")
    time.sleep(1) 

    if device(resourceId="com.miui.home:id/clearAnimView", description="清理全部任务").exists:
        device(resourceId="com.miui.home:id/clearAnimView", description="清理全部任务").click()
    else:
        device.press("home")
    
    # 启动Agent App
    time.sleep(1) 
    print("----------启动Agent App----------")
    device.app_start(package_name="com.miui.voiceassistProxy", activity=".activity.MainActivity")
    time.sleep(1)

    # 点击新话题
    new_topic_btn = device(resourceId="com.miui.voiceassist:id/host_main_new_topic", description="新话题")
    safe_click(new_topic_btn, "新话题按钮")

    # 点击输入框并输入文字
    input_box = device(resourceId="com.miui.voiceassist:id/input_asr_text_view", description="发消息或按住说话-按钮")
    safe_click(input_box, "发消息按钮")

    input_box_ = device(resourceId="com.miui.voiceassist:id/et_min_input")
    safe_click(input_box_, "发消息按钮")

    input_box_.set_text(task)  # 输入任务
    print("已输入指令")

    if screen_recoder:
        screen_recoder.start()

    # 点击发送按钮
    send_btn = device(resourceId="com.miui.voiceassist:id/btn_text_send", description = "发送")
    safe_click(send_btn, "发送按钮")
    print("----------Agent开始执行----------")

    if not is_qa_task:
        # 开始监测并采集Agent行为数据
        main_monitor_loop(device=device,
                        screen_dir=screen_dir,
                        xml_dir=xml_dir,
                        log_file=log_file,
                        poll_interval=args.poll_interval,
                        ui_dump_on_same_interval=args.ui_dump_on_same_interval,
                        render_delay_on_change=args.render_delay_on_change,
                        max_loop_time=args.max_loop_time)
    else:
        # 处理问答任务，每一个os需要单独实现
        response = main_qa_task_hyperos3(device=device)
        data = {
            "instruction": task,
            "response": response 
        }
        with open(f"{screen_dir}/qa_result.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    
    if screen_recoder:
        screen_recoder.stop_and_pull()
    

if __name__ == "__main__":
    pass



