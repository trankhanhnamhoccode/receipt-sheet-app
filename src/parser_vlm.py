import json
import re
from pathlib import Path
from typing import Any, Dict

import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info

from src.config import VLM_MODEL_ID
from src.schema import ReceiptRecord


_MODEL = None
_PROCESSOR = None


SYSTEM_PROMPT = """
Bạn là hệ thống trích xuất thông tin từ ảnh giấy biên nhận tiếng Việt.

Nhiệm vụ:
Đọc ảnh và trả về DUY NHẤT một JSON object hợp lệ.
Không markdown.
Không giải thích.
Không thêm text ngoài JSON.

Schema bắt buộc:
{
  "ten_cty": string,
  "so_cv": string,
  "ngay": string,
  "so_bien_nhan": string,
  "noi_dung": string,
  "so_luong": number|null,
  "don_gia": number|null,
  "ck": number|null,
  "ghi_chu": string
}

Quy tắc:
- Nếu không thấy trường nào thì để "" với string, hoặc null với number.
- "ten_cty" là tên của Địa chỉ/Cơ quan tổ chức
- "ngay" là ngày công văn/đơn đề nghị nếu có, định dạng dd/mm/yyyy.
- "so_cv" là nguyên văn dãy kí tự nằm sau Công văn số/ Đơn đề nghị.
- "so_bien_nhan" là số biên nhận/số phiếu nếu có, được viết phía dưới dòng GIẤY BIÊN NHẬN, và là dãy số đằng sau mã TSA. Ví dụ với TSA2607 thì "so_cv" là 2607
- "so_luong" là số lượng.
- "don_gia" là đơn giá, bỏ dấu chấm/phẩy tiền tệ.
- "ck" là số tiền chuyển khoản. Nếu không rõ phương thức thanh toán nhưng có tổng tiền/thành tiền, ưu tiên điền vào "ck".
- "ghi_chu" để "" nếu không có cảnh báo.
- Số tiền trả về dạng number, ví dụ 100000, không trả "100.000".
"""


def get_model_and_processor():
    global _MODEL, _PROCESSOR

    if _MODEL is not None and _PROCESSOR is not None:
        return _MODEL, _PROCESSOR

    device_map = "auto"

    _MODEL = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        VLM_MODEL_ID,
        torch_dtype="auto",
        device_map=device_map,
    )

    # Giảm max_pixels để tiết kiệm VRAM trên Kaggle T4.
    # Nếu ảnh nhỏ/quá mờ, có thể tăng lên 1280*28*28.
    min_pixels = 256 * 28 * 28
    max_pixels = 1024 * 28 * 28

    _PROCESSOR = AutoProcessor.from_pretrained(
        VLM_MODEL_ID,
        min_pixels=min_pixels,
        max_pixels=max_pixels,
    )

    return _MODEL, _PROCESSOR


def extract_json_from_text(text: str) -> Dict[str, Any]:
    """
    Lấy JSON từ output của model.
    Phòng trường hợp model lỡ bọc ```json ... ```.
    """

    text = text.strip()

    text = text.replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        raise ValueError(f"Không tìm thấy JSON trong output model: {text}")

    return json.loads(match.group(0))


def normalize_number(value):
    if value is None:
        return None

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return int(value)

    if isinstance(value, str):
        s = value.strip()
        if s == "":
            return None
        s = re.sub(r"[^\d]", "", s)
        if s == "":
            return None
        return int(s)

    return None


def normalize_record_dict(d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "ten_cty": d.get("ten_cty") or "",
        "so_cv": d.get("so_cv") or "",
        "ngay": d.get("ngay") or "",
        "so_bien_nhan": d.get("so_bien_nhan") or "",
        "noi_dung": d.get("noi_dung") or "",
        "so_luong": normalize_number(d.get("so_luong")),
        "don_gia": normalize_number(d.get("don_gia")),
        "tm": None,
        "ck": normalize_number(d.get("ck")),
        "ghi_chu": d.get("ghi_chu") or "",
    }


def parse_receipt_vlm(image_path: str) -> ReceiptRecord:
    model, processor = get_model_and_processor()

    image_uri = Path(image_path).resolve().as_uri()

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "image": image_uri,
                },
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                },
            ],
        }
    ]

    text = processor.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    image_inputs, video_inputs = process_vision_info(messages)

    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    )

    if torch.cuda.is_available():
        inputs = inputs.to("cuda")

    with torch.no_grad():
        generated_ids = model.generate(
            **inputs,
            max_new_tokens=512,
            do_sample=False,
        )

    generated_ids_trimmed = [
        out_ids[len(in_ids):]
        for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
    ]

    output_text = processor.batch_decode(
        generated_ids_trimmed,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )[0]

    data = extract_json_from_text(output_text)
    data = normalize_record_dict(data)

    return ReceiptRecord(**data)