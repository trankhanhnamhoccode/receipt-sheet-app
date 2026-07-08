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
    """
    Nếu WORKSHEET_NAME đã tồn tại thì dùng luôn.
    Nếu chưa có:
    - nếu có tab TEMPLATE thì copy TEMPLATE ra tab mới
    - nếu không có TEMPLATE thì tạo tab trống
    """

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


def find_next_empty_row(worksheet, check_col=1, start_row=START_ROW):
    """
    Tìm dòng trống tiếp theo dựa vào cột A/STT.
    Với sheet của bạn, dòng data đầu tiên là row 4.
    """

    col_values = worksheet.col_values(check_col)

    row = start_row

    while row <= len(col_values):
        value = str(col_values[row - 1]).strip()
        if value == "":
            return row
        row += 1

    return row


def cell_value(value):
    """
    Convert None thành chuỗi rỗng.
    Giữ số dạng int để Google Sheet tự format theo định dạng cột.
    """

    if value is None:
        return ""

    return value


def record_to_row(record: ReceiptRecord, stt: int):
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


def write_record_to_sheet(record: ReceiptRecord):
    spreadsheet = get_spreadsheet()
    worksheet = get_or_create_worksheet(spreadsheet)

    next_row = find_next_empty_row(worksheet)
    stt = next_row - START_ROW + 1

    row_values = [record_to_row(record, stt)]

    worksheet.update(
        values=row_values,
        range_name=f"A{next_row}:K{next_row}",
        value_input_option="USER_ENTERED",
    )

    sheet_url = f"https://docs.google.com/spreadsheets/d/{GOOGLE_SHEET_ID}/edit#gid={worksheet.id}"

    return {
        "ok": True,
        "worksheet_name": worksheet.title,
        "row": next_row,
        "stt": stt,
        "sheet_url": sheet_url,
    }