from html import escape
from io import BytesIO
from math import ceil
from textwrap import wrap
from zipfile import ZIP_DEFLATED, ZipFile


def _column_letter(index):
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def _xlsx_cell(value, row, col, style=0):
    ref = f"{_column_letter(col)}{row}"
    text = escape(str(value or ""))
    style_attr = f' s="{style}"' if style else ""
    return f'<c r="{ref}"{style_attr} t="inlineStr"><is><t>{text}</t></is></c>'


def _estimated_row_height(row, widths):
    height = 21
    for index, value in enumerate(row, start=1):
        if index not in (1, 2, 3, 4, 7, 10):
            continue
        text = str(value or "")
        chars_per_line = max(8, int(widths[index - 1] * 1.1))
        lines = sum(max(1, ceil(len(part) / chars_per_line)) for part in text.splitlines() or [""])
        height = max(height, min(120, 15 * lines + 6))
    return height


def build_xlsx(headers, rows):
    min_widths = [14, 16, 14, 14, 16, 20, 24, 14, 16, 24]
    max_widths = [32, 30, 28, 28, 18, 22, 55, 16, 20, 60]
    all_rows = [headers] + rows
    widths = []
    for col_index, minimum in enumerate(min_widths, start=1):
        values = [str(row[col_index - 1] or "") for row in all_rows if len(row) >= col_index]
        max_length = max([len(value) for value in values] or [0])
        widths.append(min(max(max_length + 2, minimum), max_widths[col_index - 1]))

    col_xml = "".join(
        f'<col min="{index}" max="{index}" width="{width}" customWidth="1"/>'
        for index, width in enumerate(widths, start=1)
    )
    sheet_rows = [
        '<row r="1" ht="26" customHeight="1">'
        f'{_xlsx_cell("i9 Mobilização - Relatório de Viagens", 1, 1, 1)}'
        "</row>",
        '<row r="2" ht="21" customHeight="1">'
        f'{_xlsx_cell("", 2, 1, 4)}'
        "</row>",
    ]
    header_cells = "".join(_xlsx_cell(value, 3, col_index, 1) for col_index, value in enumerate(headers, start=1))
    sheet_rows.append(f'<row r="3" ht="26" customHeight="1">{header_cells}</row>')
    for row_index, row in enumerate(rows, start=4):
        style = 2 if row_index % 2 == 0 else 3
        cells = "".join(_xlsx_cell(value, row_index, col_index, style) for col_index, value in enumerate(row, start=1))
        height = _estimated_row_height(row, widths)
        sheet_rows.append(f'<row r="{row_index}" ht="{height}" customHeight="1">{cells}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<cols>{col_xml}</cols>"
        f"<sheetData>{''.join(sheet_rows)}</sheetData>"
        f'<mergeCells count="2"><mergeCell ref="A1:{_column_letter(len(headers))}1"/>'
        f'<mergeCell ref="A2:{_column_letter(len(headers))}2"/></mergeCells>'
        f'<autoFilter ref="A3:{_column_letter(len(headers))}{len(rows) + 3}"/>'
        "</worksheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Viagens" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="4">'
        '<font><sz val="10"/><color rgb="FF000000"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '<font><sz val="10"/><color rgb="FF000000"/><name val="Calibri"/></font>'
        '<font><i/><sz val="10"/><color rgb="FF475569"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="4">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1E40AF"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2"><border/><border>'
        '<left style="thin"><color rgb="FFCBD5E1"/></left><right style="thin"><color rgb="FFCBD5E1"/></right>'
        '<top style="thin"><color rgb="FFCBD5E1"/></top><bottom style="thin"><color rgb="FFCBD5E1"/></bottom>'
        '</border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="2" fillId="0" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>'
        '</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        '</styleSheet>'
    )

    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            "</Types>"
        ).encode("utf-8"))
        archive.writestr("_rels/.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ).encode("utf-8"))
        archive.writestr("xl/_rels/workbook.xml.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            "</Relationships>"
        ).encode("utf-8"))
        archive.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
        archive.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml.encode("utf-8"))
    return output.getvalue()


def _pdf_text(value):
    return str(value or "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")[:100]


def _wrap_pdf_text(value, width, font_size):
    text = str(value or "")
    chars_per_line = max(4, int(width / (font_size * 0.48)))
    lines = []
    for part in text.splitlines() or [""]:
        lines.extend(wrap(part, width=chars_per_line, break_long_words=True) or [""])
    return lines


def _pdf_row_lines(row, widths, font_size):
    return [_wrap_pdf_text(value, max(12, width - 8), font_size) for value, width in zip(row, widths)]


def _pdf_row_height(lines, line_height, padding=6):
    return max(18, max(len(cell_lines) for cell_lines in lines) * line_height + padding * 2)


def _draw_pdf_text(commands, lines, x, y, font_name, font_size, line_height, max_lines=None):
    visible_lines = lines[:max_lines] if max_lines else lines
    if max_lines and len(lines) > max_lines and visible_lines:
        visible_lines[-1] = visible_lines[-1][: max(0, len(visible_lines[-1]) - 3)] + "..."
    for line_index, line in enumerate(visible_lines):
        commands.append(f"BT /{font_name} {font_size} Tf {x:.2f} {y - (line_index * line_height):.2f} Td ({_pdf_text(line)}) Tj ET")


def build_pdf(title, generated_at, headers, rows):
    page_width = 842
    page_height = 595
    margin_left = 24
    margin_right = 24
    margin_bottom = 34
    table_top = 500
    usable_width = page_width - margin_left - margin_right
    proportions = [0.10, 0.10, 0.09, 0.09, 0.07, 0.07, 0.20, 0.045, 0.085, 0.22]
    widths = [usable_width * proportion for proportion in proportions[:len(headers)]]
    if len(headers) and abs(sum(widths) - usable_width) > 1:
        scale = usable_width / sum(widths)
        widths = [width * scale for width in widths]

    header_lines = _pdf_row_lines(headers, widths, 8)
    header_height = _pdf_row_height(header_lines, 9, 5)
    body_rows = [row[:len(headers)] for row in rows]
    pages = []
    row_index = 0

    def new_page():
        commands = [
            "q",
            "0.118 0.251 0.686 rg",
            f"BT /F2 18 Tf {margin_left:.2f} 552 Td ({_pdf_text(title)}) Tj ET",
            "0.278 0.333 0.412 rg",
            f"BT /F1 10 Tf {margin_left:.2f} 532 Td ({_pdf_text('Gerado em ' + generated_at)}) Tj ET",
        ]
        y = table_top
        commands.append(f"0.118 0.251 0.686 rg {margin_left:.2f} {y - header_height:.2f} {usable_width:.2f} {header_height:.2f} re f")
        commands.append("1 1 1 rg")
        x = margin_left
        for lines, width in zip(header_lines, widths):
            _draw_pdf_text(commands, lines, x + 4, y - 13, "F2", 8, 9)
            x += width
        commands.append("0.796 0.835 0.882 RG")
        x = margin_left
        for width in widths:
            commands.append(f"{x:.2f} {y - header_height:.2f} {width:.2f} {header_height:.2f} re S")
            x += width
        return commands, y - header_height

    commands, y = new_page()
    while row_index < len(body_rows):
        row = body_rows[row_index]
        row_lines = _pdf_row_lines(row, widths, 7.5)
        row_height = _pdf_row_height(row_lines, 9, 6)
        available_height = y - margin_bottom
        if row_height > available_height and y < table_top - header_height:
            commands.append("Q")
            pages.append("\n".join(commands).encode("cp1252", "replace"))
            commands, y = new_page()
            available_height = y - margin_bottom

        max_lines = None
        if row_height > available_height:
            max_lines = max(1, int((available_height - 12) / 9))
            row_height = available_height

        if row_index % 2 == 0:
            commands.append(f"0.961 0.969 0.980 rg {margin_left:.2f} {y - row_height:.2f} {usable_width:.2f} {row_height:.2f} re f")
        commands.append("0.13 0.15 0.18 rg")
        x = margin_left
        for lines, width in zip(row_lines, widths):
            _draw_pdf_text(commands, lines, x + 4, y - 14, "F1", 7.5, 9, max_lines)
            x += width
        commands.append("0.796 0.835 0.882 RG")
        x = margin_left
        for width in widths:
            commands.append(f"{x:.2f} {y - row_height:.2f} {width:.2f} {row_height:.2f} re S")
            x += width
        y -= row_height
        row_index += 1

    commands.append("Q")
    pages.append("\n".join(commands).encode("cp1252", "replace"))

    font_object_number = 3
    first_page_object = 4
    kids = []
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for index, content in enumerate(pages):
        page_object_number = first_page_object + (index * 2)
        content_object_number = page_object_number + 1
        kids.append(f"{page_object_number} 0 R")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_object_number} 0 R /F2 {font_object_number} 0 R >> >> "
            f"/Contents {content_object_number} 0 R >>".encode()
        )
        objects.append(b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>".encode()

    output = BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(f"{number} 0 obj\n".encode())
        output.write(obj)
        output.write(b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n".encode())
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode())
    output.write(f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return output.getvalue()
