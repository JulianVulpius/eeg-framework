from django.db import migrations

GALLERY = ('GALLERY', 'Gallery', 'Shows several images of the media library as a grid or a slideshow.')


def merge_galleries(apps, schema_editor):
    Component = apps.get_model('eeg_api', 'Component')
    ComponentType = apps.get_model('eeg_api', 'ComponentType')
    gallery = ComponentType.objects.filter(identifier=GALLERY[0]).first()
    if gallery is None:
        return
    media, _created = ComponentType.objects.get_or_create(identifier='MEDIA', defaults={'name': 'Media'})
    Component.objects.filter(component_type=gallery).update(component_type=media)
    gallery.delete()


def split_galleries(apps, schema_editor):
    Component = apps.get_model('eeg_api', 'Component')
    identifier, name, description = GALLERY
    gallery, _created = apps.get_model('eeg_api', 'ComponentType').objects.get_or_create(
        identifier=identifier, defaults={'name': name, 'description': description})
    for component in Component.objects.filter(component_type__identifier='MEDIA'):
        if (component.parameter or {}).get('media_asset_ids'):
            Component.objects.filter(pk=component.pk).update(component_type=gallery)


class Migration(migrations.Migration):

    dependencies = [
        ('eeg_api', '0007_repeated_blocks'),
    ]

    operations = [
        migrations.RunPython(merge_galleries, split_galleries),
    ]
