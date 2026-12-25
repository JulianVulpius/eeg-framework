import logging
import os
import shutil
from datetime import datetime

from django.conf import settings

logger = logging.getLogger(__name__)

TRASH_DIR_NAME = '_trash'


def trash_root():
    return os.path.join(str(settings.MEDIA_ROOT), TRASH_DIR_NAME)


def move_to_trash(storage, name, source_path=None):
    if not name:
        return None
    try:
        source = source_path or storage.path(name)
    except NotImplementedError:
        if storage.exists(name):
            storage.delete(name)
        return None
    if not os.path.isfile(source):
        return None

    target = os.path.join(trash_root(), f"{datetime.now():%Y-%m-%d}", *name.replace('\\', '/').split('/'))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.exists(target):
        stem, ext = os.path.splitext(target)
        target = f"{stem}_{datetime.now():%H%M%S%f}{ext}"
    shutil.move(source, target)
    logger.info("Moved %s to the trash (%s)", name, target)
    from eeg_api.services.signals.signal_files import forget
    forget(storage.path(name))
    return target


def trash_usage():
    count, total = 0, 0
    for folder, _dirs, files in os.walk(trash_root()):
        for file_name in files:
            count += 1
            try:
                total += os.path.getsize(os.path.join(folder, file_name))
            except OSError:
                pass
    return count, total


def empty_trash():
    root = trash_root()
    if os.path.isdir(root):
        shutil.rmtree(root)
