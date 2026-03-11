import json
import requests
import os

ACCESS_TOKEN = os.getenv("FEISHU_ACCESS_TOKEN")
JSON_DATA_PATH = os.getenv("JSON_DATA_PATH")
JSON_DATA = os.getenv("INPUT_JSON")
OUTPUT_DIR = os.getenv("IMAGE_PATH")
FINAL_OUTPUT_FILE = os.path.join(JSON_DATA_PATH, JSON_DATA)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# 读取 JSON 文件
with open(FINAL_OUTPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

image_tokens = set()

for idx, item in enumerate(data["data"]["items"]):
    try:
        if isinstance(item, str):
            block = json.loads(item)
        else:
            block = item

        if block.get("block_type") == 27 and "image" in block:
            token = block["image"]["token"]
            image_tokens.add(token)
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print(f"⚠️ 跳过无效 block #{idx}: {e}")

print(f"🔍 共找到 {len(image_tokens)} 个唯一图片 token")

headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
success_count = 0

for token in image_tokens:
    url = f"https://open.feishu.cn/open-apis/drive/v1/medias/{token}/download"
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        if resp.status_code == 200:
            content_type = resp.headers.get("Content-Type", "").lower()
            if "png" in content_type:
                ext = "png"
            elif "gif" in content_type:
                ext = "gif"
            elif "webp" in content_type:
                ext = "webp"
            else:
                ext = "jpg"

            filepath = os.path.join(OUTPUT_DIR, f"{token}.{ext}")
            with open(filepath, "wb") as f:
                f.write(resp.content)
            print(f"✅ 已保存: {filepath}")
            success_count += 1
        else:
            print(f"❌ 下载失败 ({resp.status_code}): {token}")
            try:
                print("   错误详情:", resp.json())
            except:
                pass
    except Exception as e:
        print(f"💥 请求异常 ({token}): {e}")

print(f"\n🎉 总共成功下载 {success_count} 张图片。")