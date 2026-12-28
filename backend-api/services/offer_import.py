"""Parse supplier price lists without executing formulas or storing uploads."""
import csv
import re
from datetime import date, datetime
from io import BytesIO, StringIO
from zipfile import ZipFile

from openpyxl import load_workbook
from pydantic import ValidationError

from schemas.offer import OfferInput

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000
HEADERS = {
    "product": ("культура и сорт", "сорт", "товар", "наименование"),
    "supplier": ("поставщик",),
    "offered_on": ("дата цены", "дата"),
    "weight_kg": ("вес, кг", "вес кг", "вес упаковки, кг"),
    "price_rub": ("цена упаковки, ₽", "цена упаковки, руб", "цена, руб", "цена, ₽"),
}
MESSAGES = {
    "product": "Укажите культуру и сорт (до 160 символов)",
    "supplier": "Укажите поставщика (до 120 символов)",
    "offered_on": "Дата в формате ДД.ММ.ГГГГ или ГГГГ-ММ-ДД",
    "weight_kg": "Вес в кг больше нуля, до 3 знаков после запятой",
    "price_rub": "Цена упаковки в рублях больше нуля, до 2 знаков после запятой",
}


class ImportProblem(ValueError):
    pass


def _csv_rows(data):
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1251")
    if "\x00" in text:
        raise ImportProblem("Сохраните CSV в кодировке UTF-8 или Windows-1251.")
    first = text.partition("\n")[0]
    delimiter = ";" if ";" in first else "\t" if "\t" in first else ","
    reader = csv.reader(StringIO(text, newline=""), delimiter=delimiter, strict=True)
    for row in reader:
        yield reader.line_num, row


def _xlsx_rows(data):
    with ZipFile(BytesIO(data)) as archive:
        if len(archive.filelist) > 250 or sum(i.file_size for i in archive.filelist) > 12 * 1024 * 1024:
            raise ImportProblem("Слишком большая книга. Оставьте только лист с ценами.")
    book = load_workbook(BytesIO(data), read_only=True, keep_links=False, data_only=False)
    try:
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        for number, cells in enumerate(sheet.iter_rows(max_col=64), 1):
            # Reject formulas and Excel errors in mapped columns even with cached results.
            yield number, [None if cell.data_type in ("f", "e") else cell.value for cell in cells]
    finally:
        book.close()


def _columns(header):
    names = [str(x or "").strip().casefold().rstrip(".") for x in header]
    columns = {}
    for key, aliases in HEADERS.items():
        matches = [i for i, name in enumerate(names) if name in (*aliases, key)]
        if len(matches) != 1:
            raise ImportProblem(f"Нужен один столбец «{aliases[0]}». Проверьте заголовки по шаблону.")
        columns[key] = matches[0]
    return columns


def _normalize(key, value):
    if key == "offered_on":
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(str(value).strip(), fmt).date()
            except ValueError:
                continue
        return None
    if not isinstance(value, str):
        return value
    value = value.strip()
    if key in ("price_rub", "weight_kg"):
        if not re.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+)(?:[.,][0-9]+)?", value):
            return None
        return "".join(value.split()).replace(",", ".")
    return value if "\x00" not in value else None


def parse_upload(data: bytes, kind: str):
    rows = _xlsx_rows(data) if kind == "xlsx" else _csv_rows(data)
    valid, errors = [], []
    try:
        columns = None
        for number, row in rows:
            if number > MAX_ROWS + 1:
                raise ImportProblem(f"Допустимо до {MAX_ROWS} строк после заголовка.")
            if not any(x is not None and str(x).strip() for x in row):
                continue
            if columns is None:
                columns = _columns(row)
                continue
            fields = {key: _normalize(key, row[i] if i < len(row) else None)
                      for key, i in columns.items()}
            try:
                valid.append((number, OfferInput.model_validate(fields)))
            except ValidationError as exc:
                errors.append({"line": number, "messages": [
                    MESSAGES[issue["loc"][0]] for issue in exc.errors()
                ]})
    except ImportProblem:
        raise
    except Exception as exc:
        # Malformed ZIP/XML, CSV and text decoding errors must not expose file contents.
        raise ImportProblem("Не удалось прочитать файл. Проверьте формат CSV или XLSX.") from exc
    finally:
        rows.close()
    if not valid and not errors:
        raise ImportProblem("В файле нет предложений.")
    return valid, errors
