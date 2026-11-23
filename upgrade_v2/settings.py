"""Cấu hình chung, đọc .env trong thư mục upgrade_v2."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=False)
SYMBOLS = ("ACB", "MBB", "TCB", "VPB", "STB")
VN_ZONE = "Asia/Ho_Chi_Minh"
STREAM_URL = "wss://neoapi.vpbanks.com.vn/stock-stream/broker"
REST_URL = "https://neoapi.vpbanks.com.vn/neo-api/stock/stockDetail"
AUTH_URL = "https://external.vpbanks.com.vn/auth/token"
db_setting = Path(os.getenv("NEO_DB_PATH", "../data/liquidity.db")).expanduser()
DB_PATH = db_setting if db_setting.is_absolute() else (ROOT / db_setting).resolve()
DEMO_PATH = ROOT / "data" / "demo_liquidity.db"

