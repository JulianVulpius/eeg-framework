import re
from email.message import EmailMessage
from email.policy import SMTP

FOLDER = 'E-Mails'
MAX_SUBJECT, MAX_BODY = 200, 6000


def mail_text(given):
    given = given if isinstance(given, dict) else {}
    subject = re.sub(r'\s+', ' ', str(given.get('subject') or '')).strip()[:MAX_SUBJECT]
    return subject, str(given.get('body') or '').strip()[:MAX_BODY]


def draft(subject, body, file_name, page):
    message = EmailMessage(policy=SMTP)
    message['Subject'] = subject
    message['X-Unsent'] = '1'
    message.set_content(body + '\n', cte='quoted-printable')
    message.add_attachment(page.encode('utf-8'), maintype='text', subtype='html', filename=file_name)
    return message.as_bytes()


def draft_name(file_name):
    return f"{FOLDER}/{file_name.replace('Fragebogen_', 'E-Mail_', 1).rsplit('.', 1)[0]}.eml"
