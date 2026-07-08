import json
import traceback

import gradio as gr


from src.config import (
    PARSER_MODE,
    GRADIO_SERVER_NAME,
    GRADIO_SERVER_PORT,
    GRADIO_SHARE,
)
if PARSER_MODE == "vlm":
    from src.parser_vlm import parse_receipt_vlm as parse_receipt
else:
    from src.parser_stub import parse_receipt_stub as parse_receipt
from src.validators import validate_and_fix_record
from src.sheet_writer import write_record_to_sheet


def record_to_dict(record):
    """
    Compatible với cả Pydantic v1 và v2.
    """
    if hasattr(record, "model_dump"):
        return record.model_dump()
    return record.dict()


def process_image(image_path):
    """
    MVP:
    - Nhận ảnh từ UI
    - Tạm thời chưa dùng ảnh thật
    - Dùng parser_stub để giả lập JSON
    - Ghi vào Google Sheet
    """

    if image_path is None:
        return (
            "Chưa có ảnh.",
            {},
            "",
        )

    try:
        # Bước 1: parse giả lập
        record = parse_receipt(image_path)

        # Bước 2: validate/fix
        record = validate_and_fix_record(record)

        # Bước 3: ghi sheet
        result = write_record_to_sheet(record)

        # Bước 4: trả kết quả UI
        record_dict = record_to_dict(record)

        status = (
            f"Đã ghi thành công vào tab `{result['worksheet_name']}`, "
            f"dòng `{result['row']}`, STT `{result['stt']}`."
        )

        sheet_link = f"[Mở Google Sheet]({result['sheet_url']})"

        return status, record_dict, sheet_link

    except Exception as e:
        error_text = traceback.format_exc()
        return (
            f"Lỗi: {str(e)}",
            {"traceback": error_text},
            "",
        )


with gr.Blocks(title="Giấy biên nhận → Google Sheet") as demo:
    gr.Markdown("# Giấy biên nhận → Google Sheet")
    gr.Markdown(
        "Upload ảnh giấy biên nhận. Bản hiện tại dùng parser giả lập để test UI và Google Sheet trước."
    )

    with gr.Row():
        image_input = gr.Image(
            label="Upload ảnh giấy biên nhận",
            type="filepath",
        )

    submit_btn = gr.Button("Xử lý và ghi vào sheet", variant="primary")

    status_output = gr.Textbox(
        label="Trạng thái",
        lines=3,
    )

    json_output = gr.JSON(
        label="JSON đã parse",
    )

    link_output = gr.Markdown(
        label="Link Google Sheet",
    )

    submit_btn.click(
        fn=process_image,
        inputs=image_input,
        outputs=[
            status_output,
            json_output,
            link_output,
        ],
    )


if __name__ == "__main__":
    demo.launch(
        server_name=GRADIO_SERVER_NAME,
        server_port=GRADIO_SERVER_PORT,
        share=GRADIO_SHARE,
        inbrowser=not GRADIO_SHARE,
    )

