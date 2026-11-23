"""Chép ảnh chụp NEO đã lưu để xem offline, không ghi đè dữ liệu đang có."""
import shutil
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def prepare(root=ROOT):
    source = root / "data_sample" / "liquidity_sample.db.gz"
    target = root / "data" / "liquidity.db"
    if target.exists():
        print("DA CO SQLite; giu nguyen, khong ghi de:", target)
        return 0
    if not source.is_file():
        print("THIEU data_sample/liquidity_sample.db.gz; xem README.")
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        # Exclusive create protects an existing database, even if it appears
        # between the existence check and opening the destination.
        with target.open("xb") as destination:
            try:
                with gzip.open(source, "rb") as original:
                    shutil.copyfileobj(original, destination)
            except Exception:
                destination.close()
                target.unlink(missing_ok=True)
                raise
    except FileExistsError:
        print("SQLite vua duoc tao boi tien trinh khac; khong ghi de.")
        return 0
    print("DA CHUAN BI DU LIEU NEO THAT DA LUU DEN 23/11/2026:", target)
    print("Day la anh chup lich su, khong phai ket noi truc tiep hay du lieu mo phong.")
    return 0


if __name__ == "__main__":
    raise SystemExit(prepare())
