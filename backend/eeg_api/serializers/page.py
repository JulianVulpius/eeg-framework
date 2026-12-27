from rest_framework import serializers

from eeg_api.models import Component, Page, PageComponent, PageGroup, PageGroupPage
from eeg_api.serializers.fields import CreatorField
from eeg_api.serializers.ordered_parts import OrderedPartsMixin


class PageSerializer(OrderedPartsMixin, serializers.ModelSerializer):
    parts_field, link_model, owner_name, part_name = 'components', PageComponent, 'page', 'component'

    components = serializers.PrimaryKeyRelatedField(queryset=Component.objects.all(), many=True, required=False)
    creator = CreatorField()

    class Meta:
        model = Page
        fields = ['id', 'name', 'category', 'description', 'scope', 'components', 'creator']


class PageGroupSerializer(OrderedPartsMixin, serializers.ModelSerializer):
    parts_field, link_model, owner_name, part_name = 'pages', PageGroupPage, 'page_group', 'page'

    pages = serializers.PrimaryKeyRelatedField(queryset=Page.objects.all(), many=True, required=False)
    session_count = serializers.IntegerField(read_only=True, default=0)
    creator = CreatorField()

    class Meta:
        model = PageGroup
        fields = ['id', 'name', 'category', 'description', 'pages', 'session_count', 'creator']
