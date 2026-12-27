from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from eeg_api.models import (
    Component, Event, EventDeviceModel, EventGallery, EventGroup, EventGroupPageGroup, EventGroupPageGroupDevice,
    EventPageGroup, EventRole, MetaDataGroupInstance, Page, PageComponent, PageGroup, PageGroupPage,
)
from eeg_api.services.forms.answer_values import clone_metadata_group_instance

COPY_WORD = 'Kopie'


def copy_name(model, name):
    max_length = model._meta.get_field('name').max_length
    taken = set(model.objects.values_list('name', flat=True))
    number = 1
    while True:
        suffix = f' ({COPY_WORD})' if number == 1 else f' ({COPY_WORD} {number})'
        candidate = f'{str(name or "")[:max_length - len(suffix)].rstrip()}{suffix}'
        if candidate not in taken:
            return candidate
        number += 1


@transaction.atomic
def copy_component(component, serializer_class, context=None):
    serializer = serializer_class(data={
        'name': copy_name(Component, component.name),
        'category': component.category_id,
        'component_type': component.component_type_id,
        'description': component.description,
        'parameter': component.parameter,
    }, context=context or {})
    serializer.is_valid(raise_exception=True)
    return serializer.save()


@transaction.atomic
def copy_page(page):
    copy = Page.objects.create(name=copy_name(Page, page.name), category=page.category,
                               description=page.description, scope=page.scope)
    PageComponent.objects.bulk_create([
        PageComponent(page=copy, component_id=link.component_id, order=link.order)
        for link in PageComponent.objects.filter(page=page).order_by('order')
    ])
    return copy


@transaction.atomic
def copy_page_group(page_group):
    copy = PageGroup.objects.create(name=copy_name(PageGroup, page_group.name), category=page_group.category,
                                    description=page_group.description)
    PageGroupPage.objects.bulk_create([
        PageGroupPage(page_group=copy, page_id=link.page_id, order=link.order)
        for link in PageGroupPage.objects.filter(page_group=page_group).order_by('order')
    ])
    return copy


def _copy_phase_devices(phase, new_phase, pool):
    configs = list(EventGroupPageGroupDevice.objects.filter(phase=phase).select_related('metadata_instance').order_by('id'))
    for config in configs:
        new_config = EventGroupPageGroupDevice.objects.create(
            phase=new_phase, device_from_pool=pool[config.device_from_pool_id],
            expected_channels=config.expected_channels,
        )
        if config.metadata_instance_id:
            new_config.metadata_instance = clone_metadata_group_instance(
                source_instance=config.metadata_instance, target_object=new_config,
                creation_source=MetaDataGroupInstance.CreationSource.DEVICE_PHASE)
            new_config.save(update_fields=['metadata_instance'])
    return len(configs)


@transaction.atomic
def copy_event(event, name=None):
    name = str(name or '').strip()
    copy = Event.objects.create(
        name=name or copy_name(Event, event.name), category=event.category, description=event.description,
        event_start=event.event_start, event_end=event.event_end, logo=event.logo, poster=event.poster,
        show_poster_in_runner=event.show_poster_in_runner, location=event.location,
    )
    EventPageGroup.objects.bulk_create([
        EventPageGroup(event=copy, page_group_id=page_group_id)
        for page_group_id in EventPageGroup.objects.filter(event=event).order_by('id')
        .values_list('page_group_id', flat=True)
    ])
    EventGallery.objects.bulk_create([
        EventGallery(event=copy, media_id=item.media_id, display_order=item.display_order)
        for item in EventGallery.objects.filter(event=event).order_by('display_order', 'id')
    ])
    roles = EventRole.objects.bulk_create([
        EventRole(event=copy, name=role.name, permissions=role.permissions)
        for role in EventRole.objects.filter(event=event).order_by('id')
    ])
    pool = {}
    for row in EventDeviceModel.objects.filter(event=event).order_by('id'):
        pool[row.pk] = EventDeviceModel.objects.create(event=copy, device_model_id=row.device_model_id)

    counts = {'groups': 0, 'phases': 0, 'devices': len(pool), 'device_configs': 0, 'roles': len(roles), 'forms': 0}
    for group in EventGroup.objects.filter(event=event).order_by('id'):
        new_group = EventGroup.objects.create(event=copy, name=group.name, description=group.description)
        counts['groups'] += 1
        for phase in EventGroupPageGroup.objects.filter(event_group=group).order_by('order', 'id'):
            new_phase = EventGroupPageGroup.objects.create(event_group=new_group, page_group_id=phase.page_group_id,
                                                           order=phase.order)
            counts['phases'] += 1
            counts['device_configs'] += _copy_phase_devices(phase, new_phase, pool)

    event_ct = ContentType.objects.get_for_model(Event)
    for instance in (MetaDataGroupInstance.objects.filter(
            content_type=event_ct, object_id=event.pk,
            creation_source=MetaDataGroupInstance.CreationSource.MANUAL).order_by('created_at', 'id')):
        clone_metadata_group_instance(source_instance=instance, target_object=copy,
                                      creation_source=MetaDataGroupInstance.CreationSource.MANUAL)
        counts['forms'] += 1
    return copy, counts
