import os
import json
import requests
import csv

# === 配置 ===
ACCESS_TOKEN = os.getenv("FEISHU_ACCESS_TOKEN")
JSON_DATA_PATH = os.getenv("JSON_DATA_PATH")
JSON_DATA = os.getenv("INPUT_JSON")
FINAL_OUTPUT_FILE = os.path.join(JSON_DATA_PATH, JSON_DATA)
OUTPUT_DIR = os.getenv("SHEETS_PATH")


# 创建输出目录
os.makedirs(OUTPUT_DIR, exist_ok=True)

# === 工具函数 ===
def split_sheet_token(full_token):
    """按第一个下划线分割 token"""
    parts = full_token.split("_", 1)
    if len(parts) != 2:
        raise ValueError(f"Invalid sheet token format: {full_token}")
    return parts[0], parts[1]
def clean_table(values):
    """清理表格：移除全空的行和列（安全处理 None）"""
    if not values:
        return []

    # 确保每行是列表，并将 None 转为空字符串
    processed_rows = []
    for row in values:
        if not isinstance(row, list):
            continue  # 跳过非列表行（防御性）
        new_row = []
        for cell in row:
            if cell is None:
                new_row.append("")
            else:
                # 确保是字符串（API 返回可能是数字、bool 等）
                new_row.append(str(cell))
        processed_rows.append(new_row)

    if not processed_rows:
        return []

    # 1. 移除全空行（所有单元格都是空字符串或空白）
    filtered_rows = [
        row for row in processed_rows
        if any(cell.strip() != "" for cell in row)
    ]

    if not filtered_rows:
        return []

    # 2. 找出非空列
    num_cols = len(filtered_rows[0])
    cols_to_keep = []
    for col_idx in range(num_cols):
        for row in filtered_rows:
            if row[col_idx].strip() != "":
                cols_to_keep.append(col_idx)
                break  # 找到一个非空就足够

    if not cols_to_keep:
        return []

    # 3. 仅保留有效列
    cleaned = []
    for row in filtered_rows:
        new_row = [row[i] for i in cols_to_keep]
        cleaned.append(new_row)

    return cleaned
def read_sheet_data(spreadsheet_token, sheet_id, access_token, range_str="A1:T40"):
    """调用飞书 Sheets v2 API 读取数据"""
    url = f"https://open.feishu.cn/open-apis/sheets/v2/spreadsheets/{spreadsheet_token}/values/{sheet_id}!{range_str}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    params = {
        "valueRenderOption": "ToString",
        "dateTimeRenderOption": "FormattedString"
    }
    resp = requests.get(url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    result = resp.json()
    if result.get("code") != 0:
        raise Exception(f"API Error: {result.get('msg', 'Unknown')} (code: {result.get('code')})")
    return result["data"]["valueRange"]["values"]

# === 主逻辑 ===
print("📂 正在读取 blocks 数据...")
with open(FINAL_OUTPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

sheet_blocks = []

# 收集所有 type=30 的表格块
for idx, item in enumerate(data["data"]["items"]):
    try:
        # 兼容双重 JSON 字符串的情况
        if isinstance(item, str):
            block = json.loads(item)
        else:
            block = item

        if block.get("block_type") == 30 and "sheet" in block and "token" in block["sheet"]:
            sheet_blocks.append(block)
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        print(f"⚠️ 跳过无效 block #{idx}: {e}")

print(f"📊 共找到 {len(sheet_blocks)} 个电子表格块")

success_count = 0

for block in sheet_blocks:
    block_id = block.get("block_id", "unknown_block")
    full_token = block["sheet"]["token"]

    try:
        spreadsheet_token, sheet_id = split_sheet_token(full_token)
        print(f"\n📥 正在处理表格 (block_id: {block_id}, sheet_id: {sheet_id})...")

        # 读取表格数据
        values = read_sheet_data(spreadsheet_token, sheet_id, ACCESS_TOKEN)

        if not values:
            print(f"   ⚠️ 表格为空，跳过保存")
            continue

        # ===== 清洗数据：去除空行和空列 =====
        cleaned_values = clean_table(values)

        if not cleaned_values:
            print(f"   ⚠️ 清洗后无有效数据，跳过保存")
            continue

        # 构造文件名
        filename = f"{sheet_id}.csv"
        filepath = os.path.join(OUTPUT_DIR, filename)

        # 保存为 CSV
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(cleaned_values)

        print(f"✅ 已保存: {filepath} ({len(cleaned_values)} 行)")
        success_count += 1

    except Exception as e:
        print(f"❌ 处理失败 (block_id: {block_id}): {e}")
        import traceback
        traceback.print_exc()

print(f"\n🎉 总共成功导出 {success_count} 个表格到 '{OUTPUT_DIR}'")