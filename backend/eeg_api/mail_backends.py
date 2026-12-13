import itertools
import os
import re
import threading
from datetime import datetime

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

_lock = threading.Lock()
_counter = itertools.count(1)


def message_bytes(message):
    mime = message.message()
    return mime.as_bytes(policy=mime.policy.clone(linesep='\r\n'))


def _slug(text, limit=40):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', text or '').strip('_')[:limit] or 'mail'


class EmlFileBackend(BaseEmailBackend):

    def __init__(self, *args, file_path=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.file_path = file_path or settings.EMAIL_FILE_PATH
        self.last_files = []

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        os.makedirs(self.file_path, exist_ok=True)
        sent = 0
        self.last_files = []
        for message in email_messages:
            try:
                recipient = message.to[0] if message.to else 'unknown'
                stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                name = f"{stamp}-{next(_counter) % 1000:03d}_{_slug(recipient)}.eml"
                with _lock:
                    with open(os.path.join(self.file_path, name), 'wb') as handle:
                        handle.write(message_bytes(message))
                self.last_files.append(name)
                sent += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return sent
