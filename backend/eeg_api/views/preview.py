from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import Component, Page, PageGroup
from eeg_api.query_params import parse_id
from eeg_api.services.sessions.snapshots import preview_pages

KINDS = {'component': Component, 'page': Page, 'page_group': PageGroup}


class PreviewView(APIView):
    permission_area = 'studies'

    def get(self, request):
        named = [(kind, request.query_params.get(kind)) for kind in KINDS if request.query_params.get(kind)]
        if len(named) != 1 or parse_id(named[0][1]) is None:
            raise NotFound()
        kind, key = named[0]
        entry = KINDS[kind].objects.filter(pk=parse_id(key)).first()
        if entry is None:
            raise NotFound()
        return Response({'kind': kind, 'id': entry.pk, 'name': entry.name, 'pages': preview_pages(**{kind: entry})})
