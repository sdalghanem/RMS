"""Read-only workbook matching; never creates beneficiaries or financial records."""
import re
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from zipfile import ZipFile, BadZipFile
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from xml.etree.ElementTree import ParseError
from Management.models import Beneficiary

MAX_ROWS = 2000

def identity(value):
    text = ''.join(c for c in str(value or '') if not c.isspace() and unicodedata.category(c) != 'Cf')
    return text.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789'))

def preview_workbook(upload):
    if not upload or not upload.name.lower().endswith('.xlsx') or upload.size > 2 * 1024 * 1024:
        raise ValueError('اختر ملف Excel بصيغة xlsx لا يتجاوز 2 ميجابايت.')
    try:
        with ZipFile(upload) as archive:
            if sum(item.file_size for item in archive.infolist()) > 20 * 1024 * 1024:
                raise ValueError('حجم محتوى الملف أكبر من الحد المسموح.')
        upload.seek(0)
        book = load_workbook(upload, read_only=True, data_only=False)
    except (BadZipFile, OSError, KeyError, InvalidFileException, ParseError) as ex:
        raise ValueError('ملف Excel غير صالح.') from ex
    rows = []
    try:
        sheet = book.active
        iterator = sheet.iter_rows(values_only=True)
        header = [str(x or '').strip() for x in next(iterator, ())]
        id_columns = [i for i,v in enumerate(header) if v in ('رقم الهوية','national_number')]
        amount_columns = [i for i,v in enumerate(header) if v in ('المبلغ','amount')]
        if len(id_columns) != 1 or len(amount_columns) > 1:
            raise ValueError('استخدم عمود رقم الهوية مرة واحدة، وعمود المبلغ اختياريًا.')
        for line, values in enumerate(iterator, 2):
            if line > MAX_ROWS + 1:
                raise ValueError('الحد الأقصى 2000 صف. قسّم الملف إلى دفعات أصغر.')
            if not any(x is not None for x in values): continue
            raw = values[id_columns[0]] if id_columns[0] < len(values) else None
            nn = identity(raw)
            item = dict(line=line, nn=nn, name='', id=None, amount='', status='جاهز', valid=True)
            if not re.fullmatch(r'[0-9]{10}', nn):
                item.update(valid=False, status='رقم هوية غير صالح؛ استخدم 10 أرقام دون صيغة حسابية')
            if amount_columns and amount_columns[0] < len(values) and values[amount_columns[0]] not in (None, ''):
                try:
                    amount = Decimal(str(values[amount_columns[0]]))
                    if not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal('.01')): raise ValueError()
                    item['amount'] = format(amount, '.2f')
                except (InvalidOperation, ValueError):
                    item.update(valid=False, status='المبلغ غير صالح')
            rows.append(item)
    finally:
        book.close()
    if not rows: raise ValueError('الملف لا يحتوي على بيانات مستفيدين.')
    duplicates = Counter(row['nn'] for row in rows)
    requested = {row['nn'] for row in rows if row['valid']}
    people = defaultdict(list)
    for b in Beneficiary.objects.only('id','first_name','father_name','grand_name','last_name','national_number').iterator():
        key = identity(b.national_number)
        if key in requested: people[key].append(b)
    for row in rows:
        if not row['valid']: continue
        matches = people[row['nn']]
        if duplicates[row['nn']] > 1:
            row.update(valid=False, status='هوية مكررة داخل الملف؛ راجع الصفوف')
        elif len(matches) != 1:
            row.update(valid=False, status='غير موجود في النظام' if not matches else 'أكثر من سجل مطابق؛ تحتاج مراجعة')
        else:
            b=matches[0]
            row.update(id=str(b.pk), name=' '.join(filter(None,[b.first_name,b.father_name,b.grand_name,b.last_name])))
    return rows
