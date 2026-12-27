import unicodedata


def fold(text):
    text = unicodedata.normalize('NFC', str(text or ''))
    if not text.isprintable():
        text = ''.join(char for char in text if unicodedata.category(char) != 'Cf')
    return ' '.join(text.split()).casefold()


def is_taken(model, field, text, apart_from=None):
    others = model.objects.exclude(pk=apart_from).values_list(field, flat=True)
    return fold(text) in map(fold, others.iterator())
