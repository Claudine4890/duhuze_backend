from openpyxl import load_workbook

path = "data/Duhuze_Provider_Information_Simple.xlsx"

workbook = load_workbook(path, data_only=True)
sheet = workbook["Provider Information"]

for row_number in range(1, sheet.max_row + 1):
    print(f"\nRow {row_number}:")
    for column_number in range(1, sheet.max_column + 1):
        value = sheet.cell(row_number, column_number).value
        if value is not None:
            print(f"Column {column_number}: {value}")

workbook.close()