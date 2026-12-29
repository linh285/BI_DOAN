from pathlib import Path
from secrets import token_hex

settings = Path(__file__).with_name(".env")
if not settings.exists():
    with settings.open("x", encoding="utf-8") as output:
        for key in ("POSTGRES_PASSWORD", "ETL_PASSWORD", "BI_PASSWORD"):
            output.write(f"{key}={token_hex(24)}\n")
        output.write("DEFAULT_OWNER_EMAIL=owner@example.com\n")
        output.write(f"DEFAULT_OWNER_PASSWORD={token_hex(24)}\n")
