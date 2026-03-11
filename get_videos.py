import os
import json
import requests

# === 配置 ===
ACCESS_TOKEN = os.getenv("FEISHU_ACCESS_TOKEN")
JSON_DATA_PATH = os.getenv("JSON_DATA_PATH")
JSON_DATA = os.getenv("INPUT_JSON")
FINAL_OUTPUT_FILE = os.path.join(JSON_DATA_PATH, JSON_DATA)
OUTPUT_DIR = os.getenv("VIDEOS_PATH")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# 读取 JSON 文件
with open(FINAL_OUTPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

file_tokens = set()

# 遍历所有 block，提取 type=23（文件块）的 token
for idx, item in enumerate(data["data"]["items"]):
    try:
        if isinstance(item, str):
            block = json.loads(item)
        else:
            block = item

        # block_type == 23 表示“文件”块
        if block.get("block_type") == 23 and "file" in block and "token" in block["file"]:
            token = block["file"]["token"]
            file_tokens.add(token)
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print(f"⚠️ 跳过无效 block #{idx}: {e}")

print(f"🔍 共找到 {len(file_tokens)} 个唯一文件 token")

headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
success_count = 0

# 常见视频 MIME 类型前缀
VIDEO_MIME_PREFIXES = ("video/", "application/x-mpegURL", "application/vnd.apple.mpegurl")

for token in file_tokens:
    url = f"https://open.feishu.cn/open-apis/drive/v1/medias/{token}/download"
    try:
        resp = requests.get(url, headers=headers, timeout=60)
        if resp.status_code == 200:
            content_type = resp.headers.get("Content-Type", "").lower()

            # 判断是否为视频
            if any(content_type.startswith(prefix) for prefix in VIDEO_MIME_PREFIXES):
                # 推断扩展名
                ext = "mp4"
                if "quicktime" in content_type or "mov" in content_type:
                    ext = "mov"
                elif "avi" in content_type:
                    ext = "avi"
                elif "mkv" in content_type:
                    ext = "mkv"
                elif "webm" in content_type:
                    ext = "webm"
                elif "mpeg" in content_type or "mpg" in content_type:
                    ext = "mpg"

                filepath = os.path.join(OUTPUT_DIR, f"{token}.{ext}")
                with open(filepath, "wb") as f:
                    f.write(resp.content)
                print(f"✅ 已保存视频: {filepath} ({content_type})")
                success_count += 1
            else:
                print(f"⏭️ 跳过非视频文件 (token={token}, Content-Type={content_type})")
        else:
            print(f"❌ 下载失败 ({resp.status_code}): {token}")
            try:
                error_info = resp.json()
                print(f"   错误详情: {error_info}")
            except:
                pass
    except Exception as e:
        print(f"💥 请求异常 ({token}): {e}")

print(f"\n🎉 总共成功下载 {success_count} 个视频文件到 '{OUTPUT_DIR}'")