import gspread
from google.oauth2.service_account import Credentials

from src.config import (
    GOOGLE_SHEET_ID,
    WORKSHEET_NAME,
    TEMPLATE_WORKSHEET_NAME,
    START_ROW,
    SERVICE_ACCOUNT_FILE,
    validate_config,
)
from src.schema import ReceiptRecord


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
]


def get_gspread_client():
    validate_config()

    creds = Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=SCOPES,
    )

    return gspread.authorize(creds)


def get_spreadsheet():
    client = get_gspread_client()
    return client.open_by_key(GOOGLE_SHEET_ID)


def get_or_create_worksheet(spreadsheet):
    worksheet_names = [ws.title for ws in spreadsheet.worksheets()]

    if WORKSHEET_NAME in worksheet_names:
        return spreadsheet.worksheet(WORKSHEET_NAME)

    if TEMPLATE_WORKSHEET_NAME in worksheet_names:
        template_ws = spreadsheet.worksheet(TEMPLATE_WORKSHEET_NAME)
        new_ws = spreadsheet.duplicate_sheet(
            source_sheet_id=template_ws.id,
            new_sheet_name=WORKSHEET_NAME,
        )
        return new_ws

    return spreadsheet.add_worksheet(
        title=WORKSHEET_NAME,
        rows=200,
        cols=11,
    )


def cell_value(value):
    if value is None:
        return ""
    return value


def record_to_row(record: ReceiptRecord, stt):
    return [
        stt,
        cell_value(record.ten_cty),
        cell_value(record.so_cv),
        cell_value(record.ngay),
        cell_value(record.so_bien_nhan),
        cell_value(record.noi_dung),
        cell_value(record.so_luong),
        cell_value(record.don_gia),
        "",  # TM luôn để trống
        cell_value(record.ck),
        cell_value(record.ghi_chu),
    ]


def pad_row(row, length=11):
    row = list(row)
    if len(row) < length:
        row += [""] * (length - len(row))
    return row[:length]


def is_blank(value):
    return str(value).strip() == ""


def row_has_receipt_data(row):
    """
    Chỉ xem B:K là dữ liệu thật.
    Không dựa vào A/STT nữa.
    """
    row = pad_row(row, 11)

    # B:K, bỏ cột A/STT
    data_cells = row[1:11]

    return any(not is_blank(cell) for cell in data_cells)


def ensure_row_exists(worksheet, row_number):
    """
    Nếu user xoá nhiều row làm sheet quá ngắn,
    tự thêm row lại để update không bị hụt.
    """
    if row_number > worksheet.row_count:
        worksheet.add_rows(row_number - worksheet.row_count)


def find_next_empty_row(worksheet, start_row=START_ROW):
    """
    Tìm dòng trống đầu tiên dựa vào B:K.
    Nếu dòng đó B:K trống thì dùng được.
    """

    if worksheet.row_count < start_row:
        worksheet.add_rows(start_row - worksheet.row_count)

    total_rows = worksheet.row_count

    values = worksheet.get(f"A{start_row}:K{total_rows}")

    total_slots = total_rows - start_row + 1

    for offset in range(total_slots):
        row_number = start_row + offset

        if offset < len(values):
            row_values = values[offset]
        else:
            row_values = []

        if not row_has_receipt_data(row_values):
            return row_number

    # Nếu không còn dòng trống thì thêm 20 dòng mới
    worksheet.add_rows(20)
    return total_rows + 1


def renumber_stt(worksheet, start_row=START_ROW):
    """
    Đánh lại STT từ trên xuống theo các dòng có dữ liệu B:K.
    Dòng nào B:K trống thì clear STT.
    """

    if worksheet.row_count < start_row:
        return {}

    values = worksheet.get(f"A{start_row}:K{worksheet.row_count}")

    total_slots = worksheet.row_count - start_row + 1

    updates = []
    row_to_stt = {}
    stt = 1

    for offset in range(total_slots):
        row_number = start_row + offset

        if offset < len(values):
            row_values = pad_row(values[offset], 11)
        else:
            row_values = [""] * 11

        if row_has_receipt_data(row_values):
            updates.append({
                "range": f"A{row_number}",
                "values": [[stt]],
            })
            row_to_stt[row_number] = stt
            stt += 1
        else:
            # Nếu dòng trống mà cột A còn STT cũ thì xoá
            if not is_blank(row_values[0]):
                updates.append({
                    "range": f"A{row_number}",
                    "values": [[""]],
                })

    if updates:
        worksheet.batch_update(
            updates,
            value_input_option="USER_ENTERED",
        )

    return row_to_stt


def write_record_to_sheet(record: ReceiptRecord):
    spreadsheet = get_spreadsheet()
    worksheet = get_or_create_worksheet(spreadsheet)

    next_row = find_next_empty_row(worksheet)
    ensure_row_exists(worksheet, next_row)

    # Ghi dữ liệu trước, STT để trống tạm
    row_values = [record_to_row(record, stt="")]

    worksheet.update(
        values=row_values,
        range_name=f"A{next_row}:K{next_row}",
        value_input_option="USER_ENTERED",
    )

    # Sau khi ghi xong thì đánh lại STT toàn bảng
    row_to_stt = renumber_stt(worksheet)
    stt = row_to_stt.get(next_row, "")

    sheet_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{GOOGLE_SHEET_ID}/edit#gid={worksheet.id}"
    )

    return {
        "ok": True,
        "worksheet_name": worksheet.title,
        "row": next_row,
        "stt": stt,
        "sheet_url": sheet_url,
    }