import os
import json
import re
import datetime

DOC_ID = os.getenv("FEISHU_DOC_ID")
JSON_DATA_PATH = os.getenv("JSON_DATA_PATH")
JSON_DATA = os.getenv("INPUT_JSON")
FINAL_OUTPUT_FILE = os.path.join(JSON_DATA_PATH, JSON_DATA)
OUTPUT_MD_PATH = os.getenv("MD_OUTPUT_PATH")
OUTPUT_MD = os.getenv("MD_OUTPUT")
FINAL_OUTPUT_MD = os.path.join(OUTPUT_MD_PATH, OUTPUT_MD)
IMAGE_DIR = os.getenv("IMAGE_PATH")
SHEET_DIR = os.getenv("SHEETS_PATH")
VIDEO_DIR = os.getenv("VIDEOS_PATH")
LOG_SKIPPED = os.getenv("LOG_PATH")
BLOCK_TYPE_NAMES = {
    1: "页面",
    2: "文本",
    3: "标题1",
    4: "标题2",
    5: "标题3",
    6: "标题4",
    7: "标题5",
    8: "标题6",
    9: "标题7",
    10: "标题8",
    11: "标题9",
    12: "无序列表",
    13: "有序列表",
    14: "代码块",
    15: "引用",
    17: "待办事项",
    18: "多维表格",
    19: "高亮块",
    20: "会话卡片",
    21: "流程图 & UML",
    22: "分割线",
    23: "文件",
    24: "分栏",
    25: "分栏列",
    26: "内嵌网页",
    27: "图片",
    28: "开放平台小组件",
    29: "思维笔记",
    30: "电子表格",
    31: "表格",
    32: "表格单元格",
    33: "视图",
    34: "引用容器",
    35: "任务",
    36: "OKR",
    37: "OKR Objective",
    38: "OKR Key Result",
    39: "OKR 进展",
    40: "文档小组件",
    41: "Jira 问题",
    42: "Wiki 子目录（旧）",
    43: "画板",
    44: "议程",
    45: "议程项",
    46: "议程项标题",
    47: "议程项内容",
    48: "链接预览",
    49: "源同步块",
    50: "引用同步块",
    51: "Wiki 新版子目录",
    52: "AI 模板",
    999: "未支持 Block"
}

def extract_text_from_elements(elements):
    if not elements:
        return ""
    text = ""
    for elem in elements:
        if "text_run" in elem:
            content = elem["text_run"]["content"]
            style = elem["text_run"].get("text_element_style", {})
            if style.get("italic"):
                content = f"*{content}*"
            text += content
    return text
def block_to_md(block, block_map, indent_level=0):
    block_type = block.get("block_type")
    block_id = block.get("block_id", "unknown")
    indent = "  " * indent_level

    try:
        # ===== 标题 =====
        if 3 <= block_type <= 11:
            heading_level = block_type - 2
            heading_key = f"heading{heading_level}"
            text = extract_text_from_elements(block[heading_key]["elements"])
            return "#" * heading_level + f" {text}\n\n", None

        # ===== 普通文本 =====
        elif block_type == 2:
            text = extract_text_from_elements(block["text"]["elements"])
            return f"{text}\n\n", None

        # ===== 无序列表 =====
        elif block_type == 12:
            current_text = extract_text_from_elements(block.get("bullet", {}).get("elements", []))
            lines = [f"{indent}- {current_text}"]

            # 递归处理 children
            for child_id in block.get("children", []):
                if child_id in block_map:
                    child_block = block_map[child_id]
                    child_md, _ = block_to_md(child_block, block_map, indent_level + 1)
                    if child_md.strip():
                        lines.append(child_md.rstrip())  # 避免多余空行
                else:
                    lines.append(f"{indent}  <!-- missing child: {child_id} -->")

            return "\n".join(lines) + "\n", None

        # ===== 有序列表 =====
        elif block_type == 13:
            current_text = extract_text_from_elements(block.get("ordered", {}).get("elements", []))
            lines = [f"{indent}1. {current_text}"]

            for child_id in block.get("children", []):
                if child_id in block_map:
                    child_block = block_map[child_id]
                    child_md, _ = block_to_md(child_block, block_map, indent_level + 1)
                    if child_md.strip():
                        lines.append(child_md.rstrip())
                else:
                    lines.append(f"{indent}  <!-- missing child: {child_id} -->")

            return "\n".join(lines) + "\n", None

        # ===== 图片 =====
        elif block_type == 27:
            token = block["image"]["token"]
            ext = "png"
            for possible_ext in ["png", "jpg", "gif", "webp"]:
                if os.path.exists(os.path.join(IMAGE_DIR, f"{token}.{possible_ext}")):
                    ext = possible_ext
                    break
            md_file_dir = os.path.dirname(FINAL_OUTPUT_MD)  # e.g., "md_output/OsWT..."
            image_full_path = os.path.join(IMAGE_DIR, f"{token}.{ext}")  # e.g., "images/OsWT.../abc.png"

            # 计算相对路径
            relative_img_path = os.path.relpath(image_full_path, md_file_dir)

            # Windows 路径分隔符转为 POSIX 风格（/），因为 Markdown 只认 /
            relative_img_path = relative_img_path.replace("\\", "/")

            img_md = f"{indent}![image]({relative_img_path})\n"
            return img_md, None


        # ===== 文件（含视频）=====
        elif block_type == 23:
            token = block["file"]["token"]
            found_ext = None
            for ext in ["mp4", "mov", "avi", "mkv", "webm", "mpg"]:
                if os.path.exists(os.path.join(VIDEO_DIR, f"{token}.{ext}")):
                    found_ext = ext
                    break

            if found_ext:
                # 使用 HTML <video> 标签（兼容性最好）
                video_path = f"{VIDEO_DIR}/{token}.{found_ext}".replace("\\", "/")
                video_html = f'{indent}<video controls src="{video_path}" style="max-width:100%; height:auto;"></video>\n'
                return video_html, None
            else:
                # 非视频文件或未下载，显示文件名占位
                file_name = block["file"].get("name", "unknown_file")
                return f'{indent}[📄 文件: {file_name} (token={token})]\n', None


        # ===== 其他类型（略）=====
        elif block_type == 22:
            return f"{indent}---\n\n", None
        elif block_type == 15:
            text = extract_text_from_elements(block["quote"]["elements"])
            return f"{indent}> {text}\n\n", None

        # ===== 电子表格 (block_type=30) =====
        elif block_type == 30:
            try:
                full_token = block["sheet"]["token"]
                if "_" in full_token:
                    sheet_id = full_token.split("_", 1)[1]
                else:
                    sheet_id = full_token

                csv_path = os.path.join(SHEET_DIR, f"{sheet_id}.csv")

                if not os.path.exists(csv_path):
                    return f"{indent}<!-- 表格数据缺失: {sheet_id}.csv -->\n\n", None

                # 读取 CSV 并转为 Markdown 表格
                with open(csv_path, "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()

                if not lines:
                    return f"{indent}<!-- 空表格: {sheet_id} -->\n\n", None

                # 解析 CSV 行（简单按逗号分割，不处理引号内逗号——适用于 ToString 导出）
                table_rows = []
                for line in lines:
                    # 简单 split，若需严格 CSV 解析可改用 csv.reader，但此处为性能简化
                    row = [cell.strip().replace("|", "\\|") for cell in line.split(",")]
                    table_rows.append(row)

                if not table_rows:
                    return f"{indent}<!-- 表格解析失败: {sheet_id} -->\n\n", None

                # 构建 Markdown 表格
                md_table_lines = []
                for i, row in enumerate(table_rows):
                    # 确保所有行长度一致（补空）
                    while len(row) < max(len(r) for r in table_rows):
                        row.append("")
                    # 转义管道符并拼接
                    md_row = "| " + " | ".join(row) + " |"
                    md_table_lines.append(md_row)
                    # 插入分隔线（仅在第一行后）
                    if i == 0:
                        separator = "| " + " | ".join(["---"] * len(row)) + " |"
                        md_table_lines.append(separator)

                # 添加缩进（每行前加 indent）
                indented_table = "\n".join(f"{indent}{line}" for line in md_table_lines)
                return f"\n{indented_table}\n\n", None

            except Exception as e:
                return f"{indent}<!-- 表格渲染错误: {str(e)} -->\n\n", f"Table render error: {e}"

        # ===== 普通表格 (block_type=31, 如文档内手动创建的表格) =====
        elif block_type == 31:
            return f"{indent}<!-- 内联表格（未实现解析） -->\n\n", None
        elif block_type == 1:
            return "", "Page block"
        else:
            return "", f"Unsupported block_type: {block_type}"

    except Exception as e:
        return "", f"Error: {e}"


def main():
    with open(FINAL_OUTPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw_items = data["data"]["items"]
    blocks = []
    for idx, item_str in enumerate(raw_items):
        try:
            block = json.loads(item_str)
            blocks.append(block)
        except Exception as e:
            print(f"❌ 解析 block {idx} 失败: {e}")
    # ===== 新增：统计 block_type 分布 =====
    type_counter = {}
    for block in blocks:
        bt = block.get("block_type")
        if bt is not None:
            type_counter[bt] = type_counter.get(bt, 0) + 1
    # 打印使用的类型（按数字排序）
    print("📄 文档中使用的 Block 类型：")
    used_types = sorted(type_counter.keys())
    for bt in used_types:
        name = BLOCK_TYPE_NAMES.get(bt, f"未知类型({bt})")
        count = type_counter[bt]
        print(f"   - {name} (type={bt}): {count} 个")
    print()
    # 构建 block_id -> block 的映射
    block_map = {block["block_id"]: block for block in blocks if "block_id" in block}

    print(f"📥 共读取 {len(blocks)} 个 blocks")

    doc_id = DOC_ID
    top_blocks = [block for block in blocks if block.get("parent_id") == doc_id]
    child_blocks_count = len(blocks) - len(top_blocks)

    print(f"   - 顶层 block: {len(top_blocks)}")
    print(f"   - 子 block: {child_blocks_count}")
    print(f"   - 总计: {len(blocks)}")

    md_lines = []
    skipped_log = []

    # 统计器（通过列表引用实现“传引用”）
    stats = {
        "total_processed": 0,
        "skipped": 0
    }


    def process_block_recursive(block, indent_level=0):
        stats["total_processed"] += 1
        md, skip_reason = block_to_md(block, block_map, indent_level)
        if skip_reason:
            msg = f"[Block {block.get('block_id', 'unknown')}] type={block.get('block_type', '?')} → 跳过: {skip_reason}"
            skipped_log.append(msg)
            stats["skipped"] += 1
            print(f"⚠️  {msg}")
            return ""
        else:
            return md

    # 只从顶层开始递归
    for block in top_blocks:
        md = process_block_recursive(block, indent_level=0)
        if md.strip():
            md_lines.append(md)

    # 合并 Markdown
    md_content = "".join(md_lines)
    md_content = re.sub(r"\n{3,}", "\n\n", md_content).strip()

    # 写入文件
    with open(FINAL_OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(md_content)

    log_file_path = os.path.join(LOG_SKIPPED, f"{DOC_ID}.log")
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_header = f"\n{'=' * 60}\n📅 时间: {timestamp}\n📎 文档 ID: {doc_id}\n{'=' * 60}\n"
    if skipped_log:
        log_body = "\n".join(skipped_log)
    else:
        log_body = "✅ 本次无跳过项。"

    full_log_entry = log_header + log_body + "\n"

    with open(log_file_path, "a", encoding="utf-8") as f:
        f.write(full_log_entry)

    # 打印最终统计
    success_count = stats["total_processed"] - stats["skipped"]
    print(f"\n✅ Markdown 已生成: {os.path.abspath(OUTPUT_MD)}")
    print(f"📊 处理统计:")
    print(f"   - 顶层 block: {len(top_blocks)}")
    print(f"   - 子 block: {child_blocks_count}")
    print(f"   - 总 block 数: {len(blocks)}")
    print(f"   - 实际处理: {stats['total_processed']}")
    print(f"   - 成功渲染: {success_count}")
    print(f"   - 跳过: {stats['skipped']}")
    print(f"📋 跳过详情已追加至: {os.path.abspath(LOG_SKIPPED)}")

if __name__ == "__main__":
    main()