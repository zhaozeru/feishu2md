# get_all_chunks.py
import json
import lark_oapi as lark
from lark_oapi.api.docx.v1 import *
import os

ACCESS_TOKEN = os.getenv("FEISHU_ACCESS_TOKEN")
DOC_ID = os.getenv("FEISHU_DOC_ID")
OUTPUT_FILE_PATH = os.getenv("JSON_DATA_PATH")
OUTPUT_FILE =os.getenv("INPUT_JSON")
FINAL_OUTPUT_FILE = os.path.join(OUTPUT_FILE_PATH, OUTPUT_FILE)

if not ACCESS_TOKEN or not DOC_ID:
    print("错误：请设置 FEISHU_ACCESS_TOKEN 和 FEISHU_DOC_ID 环境变量")
    exit(1)

def fetch_and_save_feishu_doc_blocks(doc_id=DOC_ID, access_token=ACCESS_TOKEN, output_file=FINAL_OUTPUT_FILE):
    client = lark.Client.builder().enable_set_token(True).log_level(lark.LogLevel.INFO).build()

    all_items = []
    page_token = None

    while True:
        req = ListDocumentBlockRequest.builder() \
            .document_id(doc_id) \
            .page_size(500) \
            .document_revision_id(-1)

        if page_token:
            req.page_token(page_token)

        option = lark.RequestOption.builder().user_access_token(access_token).build()
        resp: ListDocumentBlockResponse = client.docx.v1.document_block.list(req.build(), option)

        if not resp.success():
            print(f"❌ 请求失败！Code: {resp.code}, Msg: {resp.msg}, LogID: {resp.get_log_id()}")
            return False

        data = resp.data
        all_items.extend(data.items or [])
        print(f"✅ 已获取 {len(all_items)} 个 blocks (has_more={data.has_more})")

        if not data.has_more:
            break
        page_token = getattr(data, 'page_token', None)

    # 转换为可序列化的 dict 列表
    items_dict = [lark.JSON.marshal(block) for block in all_items]

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({"code": 0, "msg": "success", "data": {"has_more": False, "items": items_dict}}, f,
                  ensure_ascii=False, indent=4)

    print(f"✅ 全部 {len(all_items)} 个 blocks 已保存到: {output_file}")
    return True


if __name__ == "__main__":
    if not fetch_and_save_feishu_doc_blocks():
        exit(1)