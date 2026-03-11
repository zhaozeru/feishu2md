import datetime
TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
import subprocess
import sys
import os



# ====== 配置区 ======
ACCESS_TOKEN = "u-eh9DonXuha_qUZJ6XF_nCt1g2Dakk1Ohg0GyZMk00auw"
DOC_ID_LIST = [
    "OsWTdcKQWo2Jb3xaxSJcQ8bUnFg",
    "LGnOd8WHYoJb0hxPyeTcLLWhnhf",
]

def process_single_doc(doc_id, access_token):
    """处理单个飞书文档"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    # ===== 动态路径（每个文档独立）=====
    input_json = f"feishu_json_{timestamp}.json"
    output_md = f"markdown_output_{timestamp}.md"
    image_path = f"images/{doc_id}"
    sheets_path = f"sheets/{doc_id}"
    videos_path = f"videos/{doc_id}"
    json_data_path = f"json_data/{doc_id}"
    log_path = "log"
    md_output_path = f"md_output/{doc_id}"

    # 创建目录
    for path in [image_path, sheets_path, videos_path, json_data_path, log_path, md_output_path]:
        os.makedirs(path, exist_ok=True)

    # 设置环境变量（供子脚本使用）
    env = os.environ.copy()
    env.update({
        "FEISHU_ACCESS_TOKEN": access_token,
        "FEISHU_DOC_ID": doc_id,
        "INPUT_JSON": input_json,
        "MD_OUTPUT": output_md,
        "IMAGE_PATH": image_path,
        "SHEETS_PATH": sheets_path,
        "VIDEOS_PATH": videos_path,
        "JSON_DATA_PATH": json_data_path,
        "LOG_PATH": log_path,
        "MD_OUTPUT_PATH": md_output_path,
    })

    print(f"\n📄 正在处理文档: {doc_id}")

    # 执行各步骤
    run_script_with_env("get_all_chunks.py", env)
    # run_script_with_env("get_pics.py", env)
    # run_script_with_env("get_sheets.py", env)
    # run_script_with_env("get_videos.py", env)
    run_script_with_env("json_to_markdown.py", env)

    print(f"✅ 文档 {doc_id} 处理完成！\n")

def run_script_with_env(script_name, env):
    """使用指定环境变量运行脚本"""
    print(f"  🚀 执行: {script_name}")
    result = subprocess.run(
        [sys.executable, script_name],
        cwd=os.getcwd(),
        env=env
    )
    if result.returncode != 0:
        print(f"  ❌ {script_name} 执行失败！")
        sys.exit(result.returncode)
    print(f"  ✅ {script_name} 成功\n")


if __name__ == "__main__":
    print("📄 飞书文档 → Markdown 批量转换工具\n")

    for doc_id in DOC_ID_LIST:
        try:
            process_single_doc(doc_id, ACCESS_TOKEN)
        except KeyboardInterrupt:
            print("\n⚠️ 用户中断，程序退出。")
            break
        except Exception as e:
            print(f"\n💥 处理文档 {doc_id} 时发生未预期错误: {e}")
            continue

    print("🎉 所有文档处理完毕！")