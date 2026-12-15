"""Reading and saving files. A save goes to a spare file first and then takes the old one's place, so an update that
gets stopped halfway never leaves a broken file behind."""

import json

import xlsxwriter


def read_json(file, fallback):
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else fallback


def write_json(file, data):
    spare = file.with_name(f"part-{file.name}")
    spare.write_text(json.dumps(data), encoding="utf-8")
    spare.replace(file)


def write_workbook(file, sheets):
    """Saves an Excel file. sheets is each sheet's name and its table.

    Anyone can call themselves =HYPERLINK(...) on start.gg, and Excel would run that as a formula. These two options
    save every cell of text as plain text.
    """
    spare = file.with_name(f"part-{file.name}")
    plain_text = {"strings_to_formulas": False, "strings_to_urls": False}
    with xlsxwriter.Workbook(spare, plain_text) as book:
        bold = book.add_format({"bold": True})
        for name, table in sheets.items():
            sheet = book.add_worksheet(name)
            sheet.write_row(0, 0, table.columns, bold)
            sheet.freeze_panes(1, 0)
            # a missing value is None here, which leaves its cell empty
            rows = table.astype(object).where(table.notna(), None)
            for n, row in enumerate(rows.itertuples(index=False), 1):
                sheet.write_row(n, 0, row)
    spare.replace(file)
