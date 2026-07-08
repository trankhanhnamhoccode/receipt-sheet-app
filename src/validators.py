from src.schema import ReceiptRecord


def validate_and_fix_record(record: ReceiptRecord) -> ReceiptRecord:
    """
    Validate nhẹ:
    - Nếu CK trống nhưng có số lượng và đơn giá thì tự tính CK.
    - Nếu CK có nhưng không khớp thì thêm ghi chú.
    """

    if record.tm is None:
        record.tm = None

    if record.ck is None and record.so_luong is not None and record.don_gia is not None:
        record.ck = record.so_luong * record.don_gia

    if (
        record.ck is not None
        and record.so_luong is not None
        and record.don_gia is not None
    ):
        expected = record.so_luong * record.don_gia
        if expected != record.ck:
            old_note = record.ghi_chu or ""
            warning = f"Cần kiểm tra: SL x Đơn giá = {expected}, nhưng CK = {record.ck}"
            record.ghi_chu = (old_note + " | " + warning).strip(" |")

    return record