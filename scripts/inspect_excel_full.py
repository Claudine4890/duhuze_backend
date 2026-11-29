
from openpyxl import load_workbook
from pathlib import Path

files = [
    "Duhuze_Provider_Information_Simple.xlsx",
    "Gatsibo_Smart_Nkunganire_Information_EN.xlsx"
]

for filename in files:
    path = Path("data") / filename
    workbook = load_workbook(path, read_only=True, data_only=True)

    print("\n" + "=" * 60)
    print("FILE:", filename)

    for sheet in workbook:
        print("\nSHEET:", sheet.title)

        for number, row in enumerate(
            sheet.iter_rows(values_only=True), start=1
        ):
            values = [v for v in row if v is not None]

            if values:
                print(number, values)

    workbook.close()
