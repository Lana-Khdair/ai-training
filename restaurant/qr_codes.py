from pathlib import Path

import qrcode

from config.settings import APP_BASE_URL
from restaurant.visits import (
    init_restaurant_db,
    create_table
)


QR_OUTPUT_DIR = Path("data/qr_codes")


def generate_table_qr(table_number):
    table = create_table(table_number)

    url = (
        f"{APP_BASE_URL.rstrip('/')}"
        f"/table/{table['qr_token']}"
    )

    QR_OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        QR_OUTPUT_DIR / f"table_{table_number}.png"
    )

    image = qrcode.make(url)
    image.save(output_path)

    return {
        "table_number": table_number,
        "url": url,
        "image_path": str(output_path)
    }


if __name__ == "__main__":
    init_restaurant_db()

    for table_number in range(1, 11):
        result = generate_table_qr(table_number)
        print(result)