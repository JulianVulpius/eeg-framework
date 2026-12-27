from eeg_api.models import EventGroupPageGroup


def close_gaps(group_ids):
    for group_id in group_ids:
        phases = EventGroupPageGroup.objects.filter(event_group=group_id).order_by('order', 'id')
        for position, phase in enumerate(phases, start=1):
            if phase.order != position:
                phase.order = position
                phase.save(update_fields=['order'])
