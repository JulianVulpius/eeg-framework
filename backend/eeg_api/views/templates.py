from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.permissions import user_can
from eeg_api.services.accounts.accounts import get_profile
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.studies.templates import (
    EXPERIMENTS, EXPERIMENT_AREAS, PACKS, TemplateError, add_experiment, add_pack, experiments_overview, overview,
)


def _listing(user):
    return [{**pack, 'allowed': all(user_can(user, area, 'edit') for area in pack['areas'])} for pack in overview()]


class TemplatesView(APIView):
    permission_area = 'studies'
    permission_any_areas = ('studies', 'metadata', 'triggers')

    def get(self, request):
        return Response(_listing(request.user))

    def post(self, request):
        user = request.user
        if not any(user_can(user, area, 'edit') for area in self.permission_any_areas):
            return _no_right()
        packs = request.data.get('packs') if hasattr(request.data, 'get') else None
        if not isinstance(packs, list) or not packs or any(not isinstance(pack, str) or pack not in PACKS for pack in packs):
            return Response({'packs': [f"Choose one or more of: {', '.join(PACKS)}."]}, status=status.HTTP_400_BAD_REQUEST)
        wanted = list(dict.fromkeys(packs))
        if not any(_may_add(user, pack_id) for pack_id in wanted):
            return _no_right()
        created, skipped = {}, {}
        for pack_id in wanted:
            names, reason = _add(pack_id, user)
            if names:
                created[pack_id] = names
            else:
                skipped[pack_id] = reason
        if created:
            log_action(request, 'create', label=', '.join(sorted(created)), target_type='Templates',
                       details={'packs': sorted(created), 'entries': [name for names in created.values() for name in names]})
        return Response({'created': created, 'skipped': skipped, 'templates': _listing(user)},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


def _no_right():
    return Response({'error_code': 'NO_RIGHT', 'detail': 'Missing right to edit the areas of these templates.'},
                    status=status.HTTP_403_FORBIDDEN)


def _may_add(user, pack_id):
    return all(user_can(user, area, 'edit') for area in PACKS[pack_id][1])


def _add(pack_id, user):
    if not _may_add(user, pack_id):
        return [], 'no_right'
    try:
        return add_pack(pack_id, get_profile(user).language, user), 'exists'
    except TemplateError as exc:
        return [], exc.code


def _experiments(user):
    def may_add(entry):
        return all(user_can(user, area, 'edit') for area in entry['areas'])
    return [{**entry, 'allowed': may_add(entry)} for entry in experiments_overview()]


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
            log_action(request, 'create', label=experiment, target_type='Templates',
                       details={'experiment': experiment, 'entries': names})
        return Response({'created': names, 'templates': _experiments(request.user)},
                        status=status.HTTP_201_CREATED if names else status.HTTP_200_OK)
