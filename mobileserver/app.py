import os
import time
import json
from flask import Flask, request, jsonify
from evaluator import evaluate
from preprocessor import Preprocessor
from context_manager import ContextManager

# ============ Flask 初始化 ============
app = Flask(__name__)
pre = Preprocessor()
ctx = ContextManager()

# ============ 健康检测接口 ============
@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "running", "message": "Mobile Agent Evaluation Server is active."})


# ============ OCR 测试接口 ============
@app.route("/ocr", methods=["POST"])
def ocr_endpoint():
    """
    示例请求：
    {
        "image_path": "screenshots/test.png",
        "text_input": "打开微信"
    }
    """
    data = request.get_json(force=True)
    image_path = data.get("image_path")
    text_input = data.get("text_input", "")
    try:
        ocr_result = pre.preprocess_input(image_path=image_path, text_input=text_input)
        return jsonify({
            "status": "success",
            "ocr_text": ocr_result.get("ocr_text", ""),
            "meta": {"image_path": image_path}
        })
    except Exception as e:
        return jsonify({"status": "failed", "error": str(e)}), 500


# ============ 主评估接口 ============
@app.route("/evaluate", methods=["POST"])
def evaluate_endpoint():
    """
    接收任务请求并执行完整评估
    示例：
    {
        "task_id": "task_001",
        "instruction": "打开微信并查看联系人",
        "image_path": "screenshots/home.png",
        "history": "点击微信图标 -> 打开联系人列表",
        "answer": "联系人界面显示成功"
    }
    """
    data = request.get_json(force=True)
    try:
        # 兼容移动端字段名：agent_response → answer，并强制 QA 模式
        if "agent_response" in data and "answer" not in data:
            data["answer"] = data["agent_response"]
            data["task_type"] = "QA"
        result = evaluate(data)
        return jsonify({"status": "success", "result": result})
    except Exception as e:
        return jsonify({"status": "failed", "error": str(e)}), 500


# ============ 缓存查看接口 ============
@app.route("/cache/<task_id>", methods=["GET"])
def get_cache(task_id):
    """
    查询指定任务的缓存数据。
    """
    cache_path = os.path.join("cache", f"{task_id}.json")
    if not os.path.exists(cache_path):
        return jsonify({"status": "not_found", "message": f"缓存 {task_id} 不存在"}), 404

    with open(cache_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return jsonify({"status": "success", "cache": data})


# ============ 清空缓存接口 ============
@app.route("/cache/clear", methods=["POST"])
def clear_cache():
    """
    删除所有缓存文件
    """
    cache_dir = "cache"
    count = 0
    for fname in os.listdir(cache_dir):
        if fname.endswith(".json"):
            os.remove(os.path.join(cache_dir, fname))
            count += 1
    return jsonify({"status": "success", "deleted": count})


# ============ 启动 Flask ============
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 MobileServer 启动中，监听端口 {port} ...")
    app.run(host="0.0.0.0", port=port)