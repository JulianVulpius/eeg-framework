import email
import html
import io
import re
import zipfile
from email.header import decode_header, make_header

from eeg_api.services.file_kinds import ZIP_PROBLEMS
from eeg_api.services.participants.take_home import FILE_FORMAT, MAX_FILES, TakeHomeError
from eeg_api.services.participants.take_home_answers import ANSWER_FORMAT, CODE_START, MAX_ANSWER_BYTES

MAX_PACK_BYTES = 30_000_000
MAX_UNPACKED_BYTES = 60_000_000
ZIP, OLE = (b'PK\x03\x04', b'PK\x05\x06'), b'\xd0\xcf\x11\xe0'
OFFICE = '[Content_Types].xml'
_MAIL = re.compile(rb'^(?:mime-version|received|return-path):', re.IGNORECASE | re.MULTILINE)
_UNSEEN = ('style', 'script', 'title')
_LEFT = {'thumbs.db', 'desktop.ini'}


class _Budget:

    def __init__(self):
        self.bytes = 0

    def take(self, raw):
        self.bytes += len(raw)
        if self.bytes > MAX_UNPACKED_BYTES:
            raise TakeHomeError('pack_too_large', 'The chosen files are too large when unpacked.',
                                mb=MAX_UNPACKED_BYTES // 1_000_000)
        return raw


def code_parts(text):
    return [CODE_START + part for part in text.split(CODE_START)[1:]]


def _wrong(name, code, message):
    return [(name, TakeHomeError(code, message))]


def _holds_answer(raw):
    return ANSWER_FORMAT.encode() in raw or CODE_START.encode() in raw


def _is_mail(name, raw):
    return name.lower().endswith('.eml') or bool(_MAIL.search(raw[:8000]))


def _base(name):
    return name.replace('\\', '/').rsplit('/', 1)[-1]


def _from_zip(name, raw, budget):
    try:
        archive = zipfile.ZipFile(io.BytesIO(raw))
    except (*ZIP_PROBLEMS, OSError):
        return _wrong(name, 'zip_damaged', 'This ZIP file is damaged.')
    entries = [entry for entry in archive.infolist() if not entry.is_dir()]
    if any(entry.filename == OFFICE for entry in entries):
        return _wrong(name, 'not_answer', 'This is not an answer file.')
    entries = [entry for entry in entries if not entry.filename.startswith('__MACOSX/')
               and not _base(entry.filename).startswith('.') and _base(entry.filename).lower() not in _LEFT]
    if not entries:
        return _wrong(name, 'zip_empty', 'There is no file in this ZIP file.')
    if len(entries) > MAX_FILES:
        raise TakeHomeError('too_many', f'At most {MAX_FILES} files at once.', max=MAX_FILES)
    found = []
    for entry in entries:
        label = f'{name}: {_base(entry.filename)}'
        if entry.flag_bits & 1:
            found += _wrong(label, 'zip_locked', 'This file is protected with a password.')
            continue
        try:
            with archive.open(entry) as handle:
                content = budget.take(handle.read(MAX_PACK_BYTES + 1))
        except (*ZIP_PROBLEMS, OSError):
            found += _wrong(label, 'zip_damaged', 'This ZIP file is damaged.')
            continue
        found += _sources(label, content, budget, packed=True)
    return found


def _part_name(part):
    try:
        return _base(str(make_header(decode_header(part.get_filename() or ''))))
    except (ValueError, LookupError, UnicodeError, email.errors.MessageError):
        return ''


def _without_tags(text):
    lower, shown, at = text.lower(), [], 0
    while (start := text.find('<', at)) >= 0:
        shown.append(text[at:start])
        end = text.find('>', start)
        if end < 0:
            return ' '.join(shown)
        at = end + 1
        unseen = next((tag for tag in _UNSEEN if lower.startswith(tag, start + 1)), None)
        if unseen:
            close = lower.find(f'</{unseen}', at)
            at = close if close >= 0 else len(text)
    return html.unescape(' '.join([*shown, text[at:]]))


def _text_of(part, raw):
    try:
        text = raw.decode(part.get_content_charset() or 'utf-8', 'replace')
    except LookupError:
        text = raw.decode('utf-8', 'replace')
    text = text[:4 * MAX_ANSWER_BYTES]
    return _without_tags(text) if part.get_content_type() == 'text/html' else text


def _from_mail(name, raw, budget, packed):
    found, texts, questionnaire = [], {'text/plain': [], 'text/html': []}, False
    for part in email.message_from_bytes(raw).walk():
        if part.is_multipart():
            continue
        content = budget.take(part.get_payload(decode=True) or b'')
        kind, file_name = part.get_content_type(), _part_name(part)
        if not file_name and kind in texts and part.get_content_disposition() != 'attachment':
            texts[kind].append(_text_of(part, content))
        elif content.startswith(ZIP) and not packed:
            found += [entry for entry in _from_zip(f'{name}: {file_name}', content, budget)
                      if isinstance(entry[1], bytes) and _holds_answer(entry[1])]
        elif FILE_FORMAT.encode() in content:
            questionnaire = True
        elif _holds_answer(content):
            found.append((f'{name}: {file_name}' if file_name else name, content))
    if not found:
        codes = next((codes for codes in (code_parts('\n'.join(parts)) for parts in texts.values()) if codes), [])
        found = [(name if len(codes) == 1 else f'{name} ({number})', code) for number, code in enumerate(codes, 1)]
    if found:
        return found
    if questionnaire:
        return _wrong(name, 'is_questionnaire', 'This is the questionnaire itself, not the answer file.')
    return _wrong(name, 'mail_empty', 'There is no answer file and no answer code in this e-mail.')


def _sources(name, raw, budget, packed=False):
    if len(raw) > MAX_PACK_BYTES:
        return _wrong(name, 'too_large', 'This file is too large for an answer file.')
    if raw.startswith(ZIP):
        if packed:
            return _wrong(name, 'zip_nested', 'A ZIP file inside a ZIP file is not read.')
        return _from_zip(name, raw, budget)
    if raw.startswith(OLE) and name.lower().endswith('.msg'):
        return _wrong(
            name, 'outlook_msg', 'The app cannot read Outlook files (.msg). Save the attachment of the e-mail and choose it here.'
        )
    if _is_mail(name, raw):
        try:
            return _from_mail(name, raw, budget, packed)
        except RecursionError:
            return _wrong(name, 'mail_empty', 'There is no answer file and no answer code in this e-mail.')
    return [(name, raw)]


def answer_sources(uploads):
    budget, found = _Budget(), []
    for upload in uploads:
        found += _sources(upload.name, upload.read(MAX_PACK_BYTES + 1), budget)
        if len(found) > MAX_FILES:
            raise TakeHomeError('too_many', f'At most {MAX_FILES} files at once.', max=MAX_FILES)
    return found
