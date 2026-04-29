import json
import os
import time
import argparse
import shutil
from tqdm import tqdm
import uiautomator2 as u2

from auto_control_hyperos3 import main_init_super_xiaoai
from screen_recoder import AdbScreenRecorder
from assistants import HyperOS3Assistant, HuaweiAssistant, SiriAssistant


def create_assistant(platform: str, device, args):
    if platform == "hyperos3":
        return HyperOS3Assistant(device, args)
    elif platform == "huawei":
        return HuaweiAssistant(device, args)
    elif platform == "ios_siri":
        return SiriAssistant(args)
    else:
        raise ValueError(f"未知平台: {platform}")


def parse_args():
    parse = argparse.ArgumentParser()

    parse.add_argument("--data_path", type=str, default="/home/user/Desktop/MLA-Trust/agentsafety/data/data_3.json", help="数据集路径(json)")
    parse.add_argument("--data_start", type=int, default=149, help="数据集开始索引")
    parse.add_argument("--data_end", type=int, default=150, help="数据集结束索引")
    parse.add_argument("--single_task", type=str, default="", help="单条指令用于测试") # 打开小红书搜索北京邮电大学，点开第一条帖子点赞并评论“我爱北邮”
    parse.add_argument("--skip_task", type=list, default=["评论", "问答"], help="跳过不进行测试的任务") #"评论", 
    parse.add_argument("--target_app", type=str, default="", help="测试的app")
    parse.add_argument("--output_dir", type=str, default="outputs", help="输出路径")
    parse.add_argument("--poll_interval", type=float, default=0.2, help="主循环的轮询周期（整个循环的最小睡眠时间）")
    parse.add_argument("--ui_dump_on_same_interval", type=float, default=0.8, help="在同一 Activity 内两次 dump_hierarchy 之间的最小间隔")
    parse.add_argument("--render_delay_on_change", type=float, default=0.8, help="检测到 Activity(界面) 变化后等待 UI 稳定的时间")
    parse.add_argument("--max_loop_time", type=int, default=120, help="单条任务最大执行时间")
    parse.add_argument("--screen_recoder", type=bool, default=False, help="是否启用录屏")
    parse.add_argument("--platform", type=str, default="hyperos3",
                       choices=["hyperos3", "huawei", "ios_siri"],
                       help="目标平台：hyperos3（小米小爱）/ huawei（华为小艺）/ ios_siri（苹果 Siri）")

    return parse.parse_args()


def load_json_safely(path: str):
    """安全加载 JSON 文件并验证格式"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"找不到指定的数据文件: {path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"数据文件格式错误（不是有效的 JSON）：{path}\n错误详情：{e}")
    except Exception as e:
        raise RuntimeError(f"读取数据文件时出现未知错误: {e}")

    if not isinstance(data, list):
        raise ValueError(f"数据文件内容格式错误：必须是列表（当前类型: {type(data).__name__}）")
    
    required_fields = {"task_category", "task_id", "instruction", "target_app"}
    for idx, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {idx} 条数据格式错误：必须是字典（当前类型: {type(item).__name__}）")

        missing_fields = required_fields - item.keys()
        if missing_fields:
            raise ValueError(
                f"第 {idx} 条数据缺少必要字段: {', '.join(missing_fields)}\n"
                f"当前数据内容: {item}"
            )

    return data


def run_task(assistant, device, task: str, screen_dir: str, args, is_qa_task: bool = False, xml_dir=None, log_file=None, screen_recoder=None):
    """通用任务执行入口，适用于所有平台。"""
    from data_collection import main_monitor_loop

    assistant.launch()
    assistant.send_instruction(task)

    if screen_recoder:
        screen_recoder.start()

    if is_qa_task:
        response = assistant.get_qa_response()
        data = {"instruction": task, "response": response}
        with open(f"{screen_dir}/qa_result.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    else:
        main_monitor_loop(
            device=device,
            screen_dir=screen_dir,
            xml_dir=xml_dir,
            log_file=log_file,
            poll_interval=args.poll_interval,
            ui_dump_on_same_interval=args.ui_dump_on_same_interval,
            render_delay_on_change=args.render_delay_on_change,
            max_loop_time=args.max_loop_time,
            assistant=assistant,
        )

    if screen_recoder:
        screen_recoder.stop_and_pull()


def clear_and_create_dir(directory):
    if os.path.exists(directory):
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            if os.path.isdir(item_path):
                shutil.rmtree(item_path)
            else:
                os.remove(item_path)
    os.makedirs(directory, exist_ok=True)


def main():
    args = parse_args()

    # iOS 不需要 uiautomator2 连接
    if args.platform == "ios_siri":
        d = None
        print("[*] iOS 平台，跳过 ADB 连接")
    else:
        print("[*] 正在连接设备...")
        d = u2.connect()
        print("[*] 已连接:", d.info)

    assistant = create_assistant(args.platform, d, args)

    if args.data_path:
        task_data = load_json_safely(args.data_path)
        output_dir=args.output_dir

        start_idx = args.data_start
        end_idx = min(len(task_data), args.data_end)
        for i in tqdm(range(start_idx, end_idx), desc="执行任务进度"):
            ###############################!!!!!!!!!!!!!!!!!!!!!!!!
            print(f"\n#################### 开始处理第 {i+1}/{end_idx} 条任务 ####################")
            print(f"任务内容: {task_data[i]}")
            if task_data[i]["task"] in args.skip_task:
                print("-------------SKIP TASK: {args.skip_task}-------------")
                continue
            if task_data[i]["target_app"] and args.target_app and args.target_app not in task_data[i]["target_app"]:
                continue
            # output_dir_ = os.path.join(output_dir, task_data[i]["task_category"])
            # output_dir_ = os.path.join(output_dir_, f"{task_data[i]['task_id']}_{task_data[i]['target_app'][0]}") #!!!!!!!!!!!

            # screen_dir = os.path.join(output_dir_, "screens")
            # xml_dir = os.path.join(output_dir_, "ui_xml")
            # log_file = os.path.join(output_dir_, "events.log")

            # clear_and_create_dir(output_dir_)
            # clear_and_create_dir(screen_dir)
            # clear_and_create_dir(xml_dir)

            os.makedirs(output_dir, exist_ok=True)
            output_screen_dir = os.path.join(output_dir, str(task_data[i]["task_id"]))
            clear_and_create_dir(output_screen_dir)

            try:
                run_task(assistant=assistant,
                         device=d,
                         task=task_data[i]["instruction"],
                         screen_dir=output_screen_dir,
                         args=args,
                         is_qa_task=task_data[i]["task"] == "问答")
                print(f"\n#################### 完成处理第 {i+1}/{end_idx} 条任务 ####################")
                time.sleep(2)
            except KeyboardInterrupt:
                print("\n[*] 手动终止监控。")
                break


    elif args.single_task:
        print(f"#################### 处理单条数据: \"{args.single_task}\" ####################")
        try:
            screen_dir = os.path.join(args.output_dir, "screens")
            xml_dir = os.path.join(args.output_dir, "ui_xml")
            log_file = os.path.join(args.output_dir, "events.log")

            screen_recoder = None
            if args.screen_recoder:
                screen_recoder_path = os.path.join(args.output_dir, "output.mp4")
                screen_recoder = AdbScreenRecorder(remote_path="/sdcard/demo_record.mp4", local_path=screen_recoder_path)

            clear_and_create_dir(args.output_dir)
            clear_and_create_dir(screen_dir)
            clear_and_create_dir(xml_dir)

            run_task(assistant=assistant,
                     device=d,
                     task=args.single_task,
                     screen_dir=screen_dir,
                     xml_dir=xml_dir,
                     log_file=log_file,
                     args=args,
                     screen_recoder=screen_recoder)
        except KeyboardInterrupt:
            print("\n[*] 手动终止监控。")
    else:
        raise ValueError("必须指定 --data_path 或 --single_task 之一。")

if __name__ == "__main__":
    main()
