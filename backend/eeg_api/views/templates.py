from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.permissions import user_can
from eeg_api.services.accounts import get_profile
from eeg_api.services.audit_log import log_action
from eeg_api.services.templates import (
    EXPERIMENT_AREAS, EXPERIMENTS, PACKS, TemplateError, add_experiment, add_pack, experiments_overview, overview,
)


def _listing(user):
    return [{**pack, 'allowed': all(user_can(user, area, 'edit') for area in pack['areas'])} for pack in overview()]


class TemplatesView(APIView):
    permission_area = 'studies'
    permission_any_areas = ('studies', 'metadata', 'triggers')

    def get(self, request):
        return Response(_listing(request.user))

    def post(self, request):
        if not any(user_can(request.user, area, 'edit') for area in self.permission_any_areas):
            return Response({'error_code': 'NO_RIGHT', 'detail': 'Missing right to edit the areas of these templates.'},
                            status=status.HTTP_403_FORBIDDEN)
        packs = request.data.get('packs') if hasattr(request.data, 'get') else None
        if not isinstance(packs, list) or not packs or any(not isinstance(p, str) or p not in PACKS for p in packs):
            return Response({'packs': [f"Choose one or more of: {', '.join(PACKS)}."]}, status=status.HTTP_400_BAD_REQUEST)
        wanted = list(dict.fromkeys(packs))
        if not any(all(user_can(request.user, area, 'edit') for area in PACKS[pack_id][1]) for pack_id in wanted):
            return Response({'error_code': 'NO_RIGHT', 'detail': 'Missing right to edit the areas of these templates.'},
                            status=status.HTTP_403_FORBIDDEN)
        language = get_profile(request.user).language
        created, skipped = {}, {}
        for pack_id in wanted:
            areas = PACKS[pack_id][1]
            if not all(user_can(request.user, area, 'edit') for area in areas):
                skipped[pack_id] = 'no_right'
                continue
            try:
                names = add_pack(pack_id, language, request.user)
            except TemplateError as exc:
                skipped[pack_id] = exc.code
                continue
            if names:
                created[pack_id] = names
            else:
                skipped[pack_id] = 'exists'
        if created:
            log_action(request, 'create', label='Templates', target_type='Templates',
                       details={'packs': sorted(created), 'entries': [n for names in created.values() for n in names]})
        return Response({'created': created, 'skipped': skipped, 'templates': _listing(request.user)},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


def _experiments(user):
    return [{**entry, 'allowed': all(user_can(user, area, 'edit') for area in entry['areas'])} for entry in experiments_overview()]


class ExperimentTemplatesView(APIView):
    permission_area = 'studies'

    def get(self, request):
        return Response(_experiments(request.user))

    def post(self, request):
        data = request.data if hasattr(request.data, 'get') else {}
        experiment = data.get('experiment')
        if not isinstance(experiment, str) or experiment not in EXPERIMENTS:
            return Response({'experiment': [f"Choose one of: {', '.join(EXPERIMENTS)}."]}, status=status.HTTP_400_BAD_REQUEST)
        if not all(user_can(request.user, area, 'edit') for area in EXPERIMENT_AREAS):
            return Response({'error_code': 'NO_RIGHT', 'detail': 'An experiment needs the rights to edit studies and forms.'},
                            status=status.HTTP_403_FORBIDDEN)
        try:
            names = add_experiment(experiment, data.get('tasks'), get_profile(request.user).language, request.user)
        except TemplateError as exc:
            return Response({'error_code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if names:
            log_action(request, 'create', label='Templates', target_type='Templates',
                       details={'experiment': experiment, 'entries': names})
        return Response({'created': names, 'templates': _experiments(request.user)},
                        status=status.HTTP_201_CREATED if names else status.HTTP_200_OK)
