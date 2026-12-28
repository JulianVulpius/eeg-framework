from collections import defaultdict

from eeg_api.models import EntityMetaDataRegistry, MetaDataGroupInstance
from eeg_api.query_params import parse_id


def required_form_status(content_type_id, object_ids, forms=None):
    required = list(EntityMetaDataRegistry.objects.filter(
        target_table_id=content_type_id, is_active=True, is_required=True
    ).select_related('allowed_category').order_by('allowed_category__name'))
    result = {'required': [{'id': rule.allowed_category_id, 'name': rule.allowed_category.name} for rule in required],
              'missing': {}}
    if not required:
        return result
    ids = [number for number in (parse_id(value) for value in object_ids) if number is not None]
    present = defaultdict(set)
    forms = MetaDataGroupInstance.objects if forms is None else forms.order_by()
    for object_id, category_id in forms.filter(
            content_type_id=content_type_id, object_id__in=ids).values_list('object_id', 'group__category_id'):
        present[object_id].add(category_id)
    for object_id in ids:
        gaps = [rule.allowed_category.name for rule in required if rule.allowed_category_id not in present[object_id]]
        if gaps:
            result['missing'][str(object_id)] = gaps
    return result
