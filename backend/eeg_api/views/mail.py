from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.http import HttpResponse
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.file_names import name_download
from eeg_api.models import MailLogEntry
from eeg_api.query_params import body_text
from eeg_api.services.accounts.accounts import display_name
from eeg_api.services.accounts.notifications import TEMPLATES, as_eml, entry_summary, mail_status, notify


class MailStatusView(APIView):
    permission_area = 'settings'

    def get(self, request):
        return Response({**mail_status(), 'templates': TEMPLATES, 'statuses': MailLogEntry.Status.values})


class MailTestView(APIView):
    permission_area = 'settings'

    def post(self, request):
        address = (body_text(request.data, 'to') or request.user.email or '').strip()
        if not address:
            raise ValidationError({'to': ['Enter an address or add one to your account first.']})
        try:
            validate_email(address)
        except DjangoValidationError:
            raise ValidationError({'to': ['Enter a valid e-mail address.']})
        entry = notify(None, 'test', request=request, address=address)
        return Response({'mail': entry_summary(entry)})


class MailLogSerializer(serializers.ModelSerializer):
    recipient_name = serializers.SerializerMethodField()
    triggered_by_name = serializers.SerializerMethodField()

    class Meta:
        model = MailLogEntry
        fields = ['id', 'created_at', 'recipient', 'recipient_name', 'to_address', 'template', 'language',
                  'subject', 'body', 'status', 'error', 'file_name', 'triggered_by_name']

    def get_recipient_name(self, obj):
        return display_name(obj.recipient)

    def get_triggered_by_name(self, obj):
        return display_name(obj.triggered_by)


class MailLogPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500


class MailLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MailLogSerializer
    pagination_class = MailLogPagination

    def get_queryset(self):
        qs = MailLogEntry.objects.select_related('recipient', 'triggered_by')
        params = self.request.query_params
        if params.get('status'):
            qs = qs.filter(status__in=params['status'].split(','))
        if params.get('template'):
            qs = qs.filter(template=params['template'])
        if params.get('q'):
            q = params['q'].strip()
            qs = qs.filter(Q(to_address__icontains=q) | Q(subject__icontains=q) | Q(recipient__username__icontains=q))
        return qs

    @action(detail=True, methods=['get'])
    def eml(self, request, pk=None):
        entry = self.get_object()
        response = HttpResponse(as_eml(entry), content_type='message/rfc822')
        name_download(response, f'mail_{entry.id}_{entry.template}.eml')
        return response
