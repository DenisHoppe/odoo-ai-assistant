"""Extract text from one document in a process with bounded resources."""

import csv
import io
import re
import resource
import sys
from itertools import islice
from zipfile import ZipFile


MAX_TEXT = 20_000
WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
CONTROL_CHARACTERS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


class DocumentLimit(Exception):
    pass


def _bounded(lines):
    output = []
    length = 0
    for line in lines:
        line = CONTROL_CHARACTERS.sub(' ', line).strip()
        if not line:
            continue
        length += len(line) + 1
        if length > MAX_TEXT:
            raise DocumentLimit
        output.append(line)
    return '\n'.join(output)


def _pdf(data):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise ValueError
    if len(reader.pages) > 80:
        raise DocumentLimit
    has_text = False
    for number, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or '').strip()
        if text:
            has_text = True
        yield f'[Page {number}]\n{text}' if text else f'[Page {number}: no readable text]'
    if not has_text:
        raise EOFError


def _validate_office(data):
    with ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        if len(entries) > 1500 or sum(entry.file_size for entry in entries) > 48 * 1024 * 1024:
            raise DocumentLimit


def _docx(data):
    from defusedxml.ElementTree import fromstring

    with ZipFile(io.BytesIO(data)) as archive:
        document = fromstring(archive.read('word/document.xml'))
    body = document.find(f'{WORD}body')
    if body is None:
        raise ValueError

    def paragraph_text(node):
        return ''.join(t.text or '' for t in node.iter(f'{WORD}t'))

    for node in body:
        if node.tag == f'{WORD}tbl':
            for row in node.findall(f'{WORD}tr'):
                cells = (' '.join(paragraph_text(p) for p in cell.iter(f'{WORD}p'))
                         for cell in row.findall(f'{WORD}tc'))
                yield '\t'.join(cells)
        else:
            for paragraph in node.iter(f'{WORD}p'):
                yield paragraph_text(paragraph)


def _xlsx(data):
    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
    try:
        if len(workbook.worksheets) > 20:
            raise DocumentLimit
        for sheet in workbook.worksheets:
            sheet.reset_dimensions()
            rows = sheet.iter_rows(values_only=True)
            started = False
            for number, row in enumerate(islice(rows, 2001), 1):
                if number == 2001 or len(row) > 250:
                    raise DocumentLimit
                cells = [str(cell) if cell is not None else '' for cell in row]
                if any(cells):
                    if not started:
                        yield f'[Sheet: {sheet.title}]'
                        started = True
                    yield '\t'.join(cells)
    finally:
        workbook.close()


def _text(data, suffix):
    text = data.decode('utf-8-sig')
    if any(ord(char) < 32 and char not in '\t\r\n' for char in text):
        raise ValueError
    if suffix != '.csv':
        yield text
        return
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=',;\t')
    except csv.Error:
        dialect = csv.excel
    for row in csv.reader(io.StringIO(text), dialect):
        yield '\t'.join(row)


def read_document(data, suffix):
    if suffix in ('.docx', '.xlsx'):
        _validate_office(data)
    readers = {'.pdf': _pdf, '.docx': _docx, '.xlsx': _xlsx}
    text = _bounded(readers[suffix](data) if suffix in readers else _text(data, suffix))
    if not text:
        raise EOFError
    return text


if __name__ == '__main__':
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    if sys.platform == 'linux':
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)
    try:
        sys.stdout.buffer.write(read_document(sys.stdin.buffer.read(), sys.argv[1]).encode('utf-8'))
    except DocumentLimit:
        sys.exit(2)
    except EOFError:
        sys.exit(3)
    except Exception:
        sys.exit(1)
