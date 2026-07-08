from pydantic import BaseModel
from typing import Optional


class ReceiptRecord(BaseModel):
    ten_cty: Optional[str] = ""
    so_cv: Optional[str] = ""
    ngay: Optional[str] = ""
    so_bien_nhan: Optional[str] = ""
    noi_dung: Optional[str] = ""
    so_luong: Optional[int] = None
    don_gia: Optional[int] = None
    tm: Optional[int] = None
    ck: Optional[int] = None
    ghi_chu: Optional[str] = ""