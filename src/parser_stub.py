from src.schema import ReceiptRecord


def parse_receipt_stub(image_path=None) -> ReceiptRecord:
    """
    Parser giả lập.
    Dùng để test flow ghi Google Sheet trước khi gắn VLM thật.
    """

    return ReceiptRecord(
        ten_cty="CÔNG TY QUẢN LÝ BAY MIỀN NAM - CHI NHÁNH TỔNG CÔNG TY QUẢN LÝ BAY VIỆT NAM - CÔNG TY TNHH",
        so_cv="2181/QLBMN-VP",
        ngay="07/07/2026",
        so_bien_nhan="2607080035",
        noi_dung="Cấp thẻ kiểm soát an ninh cảng hàng không có giá trị sử dụng ngắn hạn",
        so_luong=5,
        don_gia=20000,
        tm=None,
        ck=100000,
        ghi_chu=""
    )