import subprocess
import time
import os
import signal

class AdbScreenRecorder:
    def __init__(self, remote_path="/sdcard/demo_record.mp4", local_path="./output.mp4"):
        self.remote_path = remote_path
        self.local_path = local_path
        self.proc = None

    def start(self):
        """
        开启后台录屏进程
        """
        print(f"[*] 开始录屏，保存至手机: {self.remote_path}")
        # 使用 Popen 而不是 run，这样不会阻塞后续代码执行
        # command: adb shell screenrecord /sdcard/xxxx.mp4
        cmd = ["adb", "shell", "screenrecord", self.remote_path]
        
        # 启动子进程
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(1) # 等待一秒确保录屏已经实际开始

    def stop_and_pull(self):
        """
        停止录屏并拉取文件
        注意：screenrecord 需要接收 SIGINT (Ctrl+C) 信号才能正常写入视频元数据。
        直接 kill 会导致视频无法播放。
        """
        if self.proc:
            print("[*] 正在停止录屏...")
            
            # 方法：通过 adb shell 发送 kill -2 (SIGINT) 给录屏进程
            # 这是最稳妥的方法，确保 Android 端正确结束文件写入
            subprocess.run(["adb", "shell", "pkill", "-2", "screenrecord"])
            
            # 等待进程彻底结束
            self.proc.wait()
            self.proc = None
            print("[*] 录屏已停止")

            # 拉取文件到电脑
            print(f"[*] 正在导出视频到: {self.local_path}")
            subprocess.run(["adb", "pull", self.remote_path, self.local_path])
            
            # 清理手机上的临时文件
            subprocess.run(["adb", "shell", "rm", self.remote_path])
            print("[*] 完成！")
        else:
            print("[!] 没有正在运行的录屏进程")

# --- 主逻辑部分 ---

if __name__ == "__main__":
    # 1. 初始化录屏对象
    recorder = AdbScreenRecorder(local_path="my_test_video.mp4")

    try:
        # 2. 开始录屏
        recorder.start()

        # ---------------------------------------------------------
        # 3. 这里执行你的主要业务代码
        # ---------------------------------------------------------
        print(">>> 业务代码开始执行...")
        for i in range(5):
            print(f"    正在执行自动化操作步骤 {i+1}/5 ...")
            time.sleep(1) # 模拟耗时操作
        print(">>> 业务代码执行完毕！")
        # ---------------------------------------------------------

    except Exception as e:
        print(f"[!] 发生错误: {e}")
    
    finally:
        # 4. 无论业务代码是否报错，最后都停止录屏并保存
        recorder.stop_and_pull()