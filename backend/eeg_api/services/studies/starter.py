from django.db import transaction

from eeg_api.models import DeviceModel, DeviceModelEEGChannel, EEGChannel, Manufacturer

UNICORN = 'Unicorn Hybrid Black'
UNICORN_MAKER = 'g.tec'
UNICORN_CHANNELS = ('Fz', 'C3', 'Cz', 'C4', 'Pz', 'PO7', 'Oz', 'PO8')
SMARTWATCH = 'Smartwatch'


def add_unicorn():
    maker, _ = Manufacturer.objects.get_or_create(name=UNICORN_MAKER)
    unicorn = DeviceModel.objects.create(name=UNICORN, manufacturer=maker, is_eeg=True)
    for position, name in enumerate(UNICORN_CHANNELS, start=1):
        channel, _ = EEGChannel.objects.get_or_create(name=name)
        DeviceModelEEGChannel.objects.create(device_model=unicorn, eeg_channel=channel, position=position)
    return unicorn


def add_starter_devices():
    if DeviceModel.objects.exists():
        return []
    with transaction.atomic():
        add_unicorn()
        DeviceModel.objects.create(name=SMARTWATCH, is_eeg=False)
    return [UNICORN, SMARTWATCH]
