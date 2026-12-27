import json

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from eeg_api.models import Component, ComponentType, MediaAsset, Playlist, TriggerGroup
from eeg_api.query_params import parse_id, record_by_id
from eeg_api.serializers.fields import CreatorField, given_or_saved
from eeg_api.services.addons.addons import AddonError, check_media, clean_addon_parameters, sync_output_form
from eeg_api.services.sessions.presentation_flow import FLOW_SWITCHES


def _refuse_constant(name):
    raise ValueError(name)


class ComponentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComponentType
        fields = ['id', 'name', 'identifier', 'description']


class ComponentSerializer(serializers.ModelSerializer):
    MEDIA_TYPES = ('IMAGE', 'AUDIO', 'VIDEO')
    MAX_GALLERY_IMAGES = 50
    MAX_ADVANCE_S = 120
    MAX_TRANSITION_S = 3600

    creator = CreatorField()

    class Meta:
        model = Component
        fields = ['id', 'name', 'category', 'component_type', 'description', 'parameter', 'creator']

    def validate_parameter(self, value):
        if isinstance(value, str):
            try:
                value = json.loads(value, parse_constant=_refuse_constant)
            except ValueError:
                raise ValidationError("Invalid JSON format for parameters.")
        if value is not None and not isinstance(value, dict):
            raise ValidationError("Invalid JSON format for parameters.")
        return value

    def validate(self, attrs):
        component_type = given_or_saved(self, attrs, 'component_type')
        params = given_or_saved(self, attrs, 'parameter')
        identifier = component_type.identifier if component_type is not None else None
        if identifier == 'MEDIA':
            attrs['parameter'] = self._clean_media_parameters(params)
        elif identifier == 'DOCUMENT':
            attrs['parameter'] = self._clean_document_parameters(params)
        elif identifier == 'ADDON':
            attrs['parameter'] = self._clean_addon_parameters(params)
        elif identifier == 'PRESENTATION':
            attrs['parameter'] = self._clean_presentation_parameters(params)
        return attrs

    @classmethod
    def _clean_flow(cls, flow):
        if not flow:
            return None
        if not isinstance(flow, dict):
            raise ValidationError({"parameter": "The course of a presentation must be a set of switches."})
        try:
            seconds = float(flow.get('transitionTimeS') or 0)
        except (TypeError, ValueError):
            seconds = -1.0
        if not 0 <= seconds <= cls.MAX_TRANSITION_S:
            raise ValidationError({"parameter": f"The transition may take 0 to {cls.MAX_TRANSITION_S} seconds."})
        return {**{name: bool(flow.get(name)) for name in FLOW_SWITCHES}, 'transitionTimeS': seconds}

    @classmethod
    def _clean_presentation_parameters(cls, params):
        params = dict(params or {})
        playlist = record_by_id(Playlist, params.get('playlist'))
        if playlist is None:
            raise ValidationError({"parameter": "Choose a playlist."})
        group = record_by_id(TriggerGroup, params.get('trigger_group'))
        return {
            'playlist': playlist.pk,
            'trigger_group': group.pk if group else None,
            'required': params.get('required', True) is not False,
            'flow': cls._clean_flow(params.get('flow')),
        }

    def _clean_addon_parameters(self, params):
        previous = None
        if self.instance is not None and self.instance.component_type.identifier == 'ADDON':
            previous = self.instance.parameter
        try:
            cleaned = clean_addon_parameters(params, previous)
            check_media(cleaned['media_asset_ids'])
        except AddonError as exc:
            raise ValidationError({"parameter": str(exc)})
        return cleaned

    @staticmethod
    def _sync_addon(validated_data, instance=None):
        component_type = validated_data.get('component_type', getattr(instance, 'component_type', None))
        params = validated_data.get('parameter')
        if component_type is not None and component_type.identifier == 'ADDON' and isinstance(params, dict) \
                and params.get('html'):
            name = validated_data.get('name') or getattr(instance, 'name', '') or params['manifest']['name']
            validated_data['parameter'] = sync_output_form(name, params)

    def create(self, validated_data):
        self._sync_addon(validated_data)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        self._sync_addon(validated_data, instance)
        return super().update(instance, validated_data)

    @staticmethod
    def _seconds(params, name):
        try:
            return max(0, int(params.get(name) or 0))
        except (TypeError, ValueError):
            raise ValidationError({"parameter": f"{name} must be a whole number."})

    def _clean_document_parameters(self, params):
        params = dict(params or {})
        asset = record_by_id(MediaAsset, params.get('media_asset_id'))
        if asset is None or asset.media_type != 'DOCUMENT':
            raise ValidationError({"parameter": "Choose a document (e.g. a PDF) from the media library."})
        return {
            'media_asset_id': asset.pk,
            'caption': str(params.get('caption') or ''),
            'require_confirm': bool(params.get('require_confirm')),
            'confirm_text': str(params.get('confirm_text') or '')[:300],
        }

    def _clean_gallery_parameters(self, params):
        params = dict(params or {})
        raw_ids = params.get('media_asset_ids') or []
        if not isinstance(raw_ids, list):
            raise ValidationError({"parameter": "media_asset_ids must be a list."})
        ids = []
        for value in raw_ids:
            number = parse_id(value)
            if number is None:
                raise ValidationError({"parameter": "media_asset_ids must contain ids."})
            if number not in ids:
                ids.append(number)
        if not ids:
            raise ValidationError({"parameter": "Choose at least one image from the media library."})
        if len(ids) > self.MAX_GALLERY_IMAGES:
            raise ValidationError({"parameter": f"At most {self.MAX_GALLERY_IMAGES} images."})
        images = set(MediaAsset.objects.filter(pk__in=ids, media_type='IMAGE').values_list('pk', flat=True))
        if images != set(ids):
            raise ValidationError({"parameter": "Several files at once can only be images of the media library."})
        is_slideshow = params.get('layout') == 'slideshow'
        return {
            'media_asset_ids': ids,
            'caption': str(params.get('caption') or ''),
            'layout': 'slideshow' if is_slideshow else 'grid',
            'auto_advance_seconds': min(self.MAX_ADVANCE_S, self._seconds(params, 'auto_advance_seconds')) if is_slideshow else 0,
            'require_all_viewed': bool(params.get('require_all_viewed')) and is_slideshow,
        }

    def _clean_media_parameters(self, params):
        params = dict(params or {})
        several = params.get('media_asset_ids') or []
        if isinstance(several, list) and len(several) == 1:
            params['media_asset_id'] = several[0]
        elif several:
            return self._clean_gallery_parameters(params)
        asset = record_by_id(MediaAsset, params.get('media_asset_id'))
        if asset is None:
            raise ValidationError({"parameter": "Choose an image, audio or video file from the media library."})
        if asset.media_type not in self.MEDIA_TYPES:
            raise ValidationError({"parameter": "Only images, audio and video can be shown in the session."})
        min_seconds = self._seconds(params, 'min_seconds')
        return {
            'media_asset_id': asset.pk,
            'caption': str(params.get('caption') or ''),
            'min_seconds': min_seconds if asset.media_type == 'IMAGE' else 0,
            'require_complete': bool(params.get('require_complete')) and asset.media_type != 'IMAGE',
            'autoplay': bool(params.get('autoplay')) and asset.media_type != 'IMAGE',
        }
