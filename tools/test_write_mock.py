import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from src.parser_stub import parse_receipt_stub
from src.validators import validate_and_fix_record
from src.sheet_writer import write_record_to_sheet


def main():
    record = parse_receipt_stub()
    record = validate_and_fix_record(record)

    result = write_record_to_sheet(record)

    print("Ghi sheet thành công!")
    print(f"Tab: {result['worksheet_name']}")
    print(f"Dòng: {result['row']}")
    print(f"STT: {result['stt']}")
    print(f"Link: {result['sheet_url']}")


if __name__ == "__main__":
    main()