import pandas as pd
from openpyxl import load_workbook

def read_devices(file_path):
    """
    Excel dosyasındaki cihazları okur ve liste olarak döndürür.
    """
    df = pd.read_excel(file_path)
    return df.to_dict(orient="records")

def update_device_hostname(
    file_path,
    old_hostname,
    new_hostname,
):
    """
    Excel envanterindeki eski hostname değerini
    yeni hostname ile değiştirir.
    """

    workbook = load_workbook(
        file_path
    )

    worksheet = workbook.active

    headers = {
        cell.value: cell.column
        for cell in worksheet[1]
    }

    hostname_column = headers.get(
        "Hostname"
    )

    if not hostname_column:
        workbook.close()

        raise ValueError(
            "Excel dosyasında Hostname sütunu bulunamadı."
        )

    device_found = False

    for row in range(
        2,
        worksheet.max_row + 1,
    ):
        cell = worksheet.cell(
            row=row,
            column=hostname_column,
        )

        current_hostname = str(
            cell.value or ""
        ).strip()

        if (
            current_hostname.lower()
            == old_hostname.strip().lower()
        ):
            cell.value = new_hostname

            device_found = True

            break

    if not device_found:
        workbook.close()

        raise ValueError(
            f"Excel envanterinde cihaz bulunamadı: "
            f"{old_hostname}"
        )

    workbook.save(
        file_path
    )

    workbook.close()

    return {
        "status": "SUCCESS",
        "old_hostname": old_hostname,
        "new_hostname": new_hostname,
    }