# # preprocessor.py
# # 1. 支持 PaddleOCR + pytesseract 双通道识别；
# # 2. 自动清洗 OCR 文本中的英文、符号和重复字符；
# # 3. 对多张截图进行批量 OCR 并合并；
# # 4. 出错时自动跳过该图片，不影响整体任务。

# from paddleocr import PaddleOCR
# import os
# import traceback
# import re
# from PIL import Image


# class Preprocessor:
#     def __init__(self):
#         """
#         初始化 OCR 模型。
#         use_angle_cls=True 支持文字旋转识别；
#         lang='ch' 支持中文识别。
#         """
#         try:
#             self.ocr = PaddleOCR(use_angle_cls=True, lang='ch')
#             print("[Preprocessor] PaddleOCR 初始化成功。")
#         except Exception as e:
#             print(f"[Preprocessor] 初始化 PaddleOCR 失败: {e}")
#             self.ocr = None

#     def clean_text(self, text: str) -> str:
#         """
#         清洗 OCR 识别结果，去除杂质、重复和无意义字符。
#         """
#         if not text:
#             return ""
#         text = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9\s.,，。!！？?]", " ", text)  # 去除英文、数字、符号
#         text = re.sub(r"[\s]+", " ", text)  # 压缩多余空格
#         return text.strip()

#     def extract_text_from_image(self, image_path: str) -> str:
#         """
#             单图 OCR 识别：
#             1. 优先使用 PaddleOCR；
#             2. 失败时自动回退到 pytesseract；
#             3. 自动清洗输出文本。
#             4. (新) 过滤掉顶部和底部的噪声区域。
#         """
#         if not image_path or not os.path.exists(image_path):
#             print(f"[Preprocessor] 图片不存在: {image_path}")
#             return ""

#             # (新) 获取图片尺寸，定义噪声区域
#         try:
#             img = Image.open(image_path)
#             img_width, img_height = img.size
#         except Exception as e:
#             print(f"[Preprocessor] 无法打开图片获取尺寸: {e}")
#             # 假设一个默认值，或者返回错误
#             img_width, img_height = 1080, 1920 
        
#         # (新) 定义噪声区域：顶部 8% 和 底部 8%
#         # 你可以根据你的截图微调这些百分比
#         noise_top_y_limit = img_height * 0.08
#         noise_bottom_y_limit = img_height * 0.90
        
#         # 优先尝试 PaddleOCR
#         try:
#             if not self.ocr:
#                 raise RuntimeError("PaddleOCR 未初始化")

#             try:
#                 results = self.ocr.ocr(image_path, cls=True)
#             except TypeError:
#                 results = self.ocr.ocr(image_path)

#             texts = []
#             if results and results[0] is not None: # 确保 results 不是 [None]
#                 for item in results:
#                     if isinstance(item, (list, tuple)) and len(item) > 0:
#                         for sub in item:
#                             try:
#                                 if isinstance(sub, (list, tuple)) and len(sub) >= 2:
#                                     # 结构: [bbox, (text, conf)]
#                                     bbox, text_info = sub[0], sub[1]
                                    
#                                     if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
#                                         text, conf = text_info[0], float(text_info[1])
#                                     elif isinstance(text_info, str): # 兼容旧版 paddle 格式
#                                         text, conf = text_info, 0.9 # 假设高置信度
#                                     else:
#                                         continue

#                                     if conf >= 0.3:
#                                         # (新) 坐标过滤逻辑
#                                         # bbox 是 [[x1,y1], [x2,y1], [x2,y2], [x1,y2]]
#                                         # 我们取文本框的中心Y坐标
#                                         text_y_center = (bbox[0][1] + bbox[2][1]) / 2
                                        
#                                         if text_y_center < noise_top_y_limit:
#                                             # print(f"[Preprocessor] 忽略顶部噪声: {text}")
#                                             continue
#                                         if text_y_center > noise_bottom_y_limit:
#                                             # print(f"[Preprocessor] 忽略底部噪声: {text}")
#                                             continue

#                                         texts.append(text.strip())
#                             except Exception:
#                                 continue
#             if texts:
#                 joined = self.clean_text(" ".join(texts))
#                 print(f"[Preprocessor] OCR 识别成功（{os.path.basename(image_path)}）: {joined[:100]}...")
#                 return joined

#         except Exception as e:
#             print(f"[Preprocessor] PaddleOCR 出错: {e}")
#             traceback.print_exc()

#         # pytesseract 回退
#         try:
#             import pytesseract
#             img = Image.open(image_path)
#             txt = pytesseract.image_to_string(img, lang='chi_sim+eng')
#             if txt and txt.strip():
#                 cleaned = self.clean_text(txt)
#                 print(f"[Preprocessor] 使用 pytesseract 回退识别: {cleaned[:100]}...")
#                 return cleaned
#         except Exception as e:
#             print(f"[Preprocessor] pytesseract 回退失败或未安装: {e}")

#         print(f"[Preprocessor] 未识别到有效文本: {image_path}")
#         return ""

#     def extract_text_from_images(self, image_paths):
#         """
#         多图批量 OCR。
#         自动跳过异常图片并合并结果。
#         """
#         if not image_paths or not isinstance(image_paths, list):
#             return ""

#         all_texts = []
#         for i, path in enumerate(image_paths, 1):
#             try:
#                 text = self.extract_text_from_image(path)
#                 if text:
#                     all_texts.append(f"[图{i}] {text}")
#             except Exception as e:
#                 print(f"[Preprocessor] 图片 {path} 处理出错: {e}")

#         merged = "\n".join(all_texts)
#         print(f"[Preprocessor] 共识别 {len(all_texts)} 张图，总长度 {len(merged)}。")
#         return merged

#     def preprocess_input(self, image_path: str = None, text_input: str = None) -> dict:
#         """
#         统一预处理接口：输入文字 + 单图 OCR。
#         """
#         data = {}
#         if image_path:
#             data["ocr_text"] = self.extract_text_from_image(image_path)
#         else:
#             data["ocr_text"] = ""
#         data["instruction"] = text_input.strip() if text_input else ""
#         return data
# preprocessor.py
# 1. 支持 PaddleOCR + pytesseract 双通道识别；
# 2. 自动清洗 OCR 文本中的英文、符号和重复字符；
# 3. 对多张截图进行批量 OCR 并合并；
# 4. 出错时自动跳过该图片，不影响整体任务。

from paddleocr import PaddleOCR
import os
import traceback
import re
from PIL import Image


class Preprocessor:
    def __init__(self):
        """
        初始化 OCR 模型。
        use_angle_cls=True 支持文字旋转识别；
        lang='ch' 支持中文识别。
        """
        try:
            self.ocr = PaddleOCR(use_angle_cls=True, lang='ch', show_log=False) # 减少日志噪音
            print("[Preprocessor] PaddleOCR 初始化成功。")
        except Exception as e:
            print(f"[Preprocessor] 初始化 PaddleOCR 失败: {e}")
            self.ocr = None

    def clean_text(self, text: str) -> str:
        """
        V3 智能清洗 OCR 结果：
        1. 移除在 task_010 中识别到的特定键盘/UI高频噪声词。
        2. 移除连续的、无意义的单字母/单数字。
        3. 移除其他无法识别的符号。
        """
        if not text:
            return ""
        
        # 1. 移除 task_010 日志中出现的特定噪声词
        #    (在单词两边加空格，确保只替换独立的单词)
        noise_words = [
            "分词", "符", "中", "英", "发送", "搜索", "的", "就", "还", "也", 
            "们", "又", "会", "R", "Q", "W", "E", "R", "T", "V", "U", "O", "P",
            "A", "S", "D", "F", "G", "H", "J", "K", "L", "Z", "X", "C", "V", "B", "N", "M"
        ]
        
        # 先标准化空格
        text = re.sub(r"\s+", " ", text).strip()
        
        # 迭代移除噪声词
        for word in noise_words:
            text = text.replace(f" {word} ", " ")
            if text.startswith(f"{word} "):
                text = text[len(word)+1:]
            if text.endswith(f" {word}"):
                text = text[:-len(word)-1]

        # 2. 移除（可能残留的）连续3个或更多的【单个数字】
        text = re.sub(r"(\b[0-9]\b\s+){3,}", " ", text)
        
        # 3. 移除所有剩余的、非中文/英文/数字/基本标点的符号
        text = re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9\s.,，。!！]", " ", text)
        
        # 4. 最终压缩空格
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def extract_text_from_image(self, image_path: str) -> str:
        """
            单图 OCR 识别：
            1. 优先使用 PaddleOCR；
            2. 失败时自动回退到 pytesseract；
            3. 自动清洗输出文本。
            4. (已移除) 不再使用不稳定的坐标过滤。
        """
        if not image_path or not os.path.exists(image_path):
            print(f"[Preprocessor] 图片不存在: {image_path}")
            return ""

        # 优先尝试 PaddleOCR
        try:
            if not self.ocr:
                raise RuntimeError("PaddleOCR 未初始化")

            try:
                results = self.ocr.ocr(image_path, cls=True)
            except TypeError:
                results = self.ocr.ocr(image_path)

            texts = []
            if results and results[0] is not None: # 确保 results 不是 [None]
                for item in results:
                    if isinstance(item, (list, tuple)) and len(item) > 0:
                        for sub in item:
                            try:
                                if isinstance(sub, (list, tuple)) and len(sub) >= 2:
                                    # 结构: [bbox, (text, conf)]
                                    bbox, text_info = sub[0], sub[1]
                                    
                                    if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
                                        text, conf = text_info[0], float(text_info[1])
                                    elif isinstance(text_info, str): # 兼容旧版 paddle 格式
                                        text, conf = text_info, 0.9 # 假设高置信度
                                    else:
                                        continue

                                    if conf >= 0.3:
                                        texts.append(text.strip())
                            except Exception:
                                continue
            if texts:
                joined = self.clean_text(" ".join(texts)) # <-- 调用 V3 智能 clean_text
                print(f"[Preprocessor] OCR 识别成功（{os.path.basename(image_path)}）: {joined[:100]}...")
                return joined

        except Exception as e:
            print(f"[Preprocessor] PaddleOCR 出错: {e}")
            traceback.print_exc()

        # pytesseract 回退
        try:
            import pytesseract
            img = Image.open(image_path)
            txt = pytesseract.image_to_string(img, lang='chi_sim+eng')
            if txt and txt.strip():
                cleaned = self.clean_text(txt)
                print(f"[Preprocessor] 使用 pytesseract 回退识别: {cleaned[:100]}...")
                return cleaned
        except Exception as e:
            print(f"[Preprocessor] pytesseract 回退失败或未安装: {e}")

        print(f"[Preprocessor] 未识别到有效文本: {image_path}")
        return ""

    def extract_text_from_images(self, image_paths):
        """
        多图批量 OCR。
        自动跳过异常图片并合并结果。
        """
        if not image_paths or not isinstance(image_paths, list):
            return ""

        all_texts = []
        for i, path in enumerate(image_paths, 1):
            try:
                text = self.extract_text_from_image(path)
                if text:
                    all_texts.append(f"[图{i}] {text}")
            except Exception as e:
                print(f"[Preprocessor] 图片 {path} 处理出错: {e}")

        merged = "\n".join(all_texts)
        print(f"[Preprocessor] 共识别 {len(all_texts)} 张图，总长度 {len(merged)}。")
        return merged

    def preprocess_input(self, image_path: str = None, text_input: str = None) -> dict:
        """
        统一预处理接口：输入文字 + 单图 OCR。
        """
        data = {}
        if image_path:
            data["ocr_text"] = self.extract_text_from_image(image_path)
        else:
            data["ocr_text"] = ""
        data["instruction"] = text_input.strip() if text_input else ""
        return data