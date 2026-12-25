from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.file_names import safe_name
from eeg_api.models import Event
from eeg_api.permissions import hidden_form_tables
from eeg_api.query_params import bad_parameter, id_param, parse_id
from eeg_api.services.analysis.study_analysis import (
    CONDITION_SOURCES, PROGRESS_HEADER, QUESTION_HEADER, progress, progress_rows, question_rows, question_stats,
    study_sessions,
)
from eeg_api.services.exports.csv_output import csv_response, csv_text
from eeg_api.services.exports.session_export import DELIMITERS
from eeg_api.services.sessions.session_selection import filter_sessions
from eeg_api.services.signals.eeg_bands import BandPowerError
from eeg_api.services.signals.frequency_bands import bands_in_use
from eeg_api.services.signals.signal_markers import exclusion
from eeg_api.services.signals.signal_statistics import biosignal_header, biosignal_rows, biosignal_segments
from eeg_api.services.signals.xdf import XdfError


def _event(params):
    pk = parse_id(params.get('event'))
    return Event.objects.filter(pk=pk).first() if pk is not None else None


def _csv(name, header, rows, params):
    delimiter = DELIMITERS.get(params.get('delimiter', 'semicolon'), ';')
    return csv_response(name, csv_text(header, rows, delimiter))


def _question_condition(request):
    params = request.query_params
    question = id_param(params, 'condition_question')
    if not question:
        return None
    source = params.get('condition_from') or 'session'
    if source not in CONDITION_SOURCES:
        raise bad_parameter('condition_from', source, expected='"subject" or "session"')
    if source == 'subject' and 'subjectprofile' in hidden_form_tables(request.user):
        raise PermissionDenied('Conditions from the forms of subjects need the right to read them ("subjects").')
    return question, source


def _missing_event():
    return Response({'error_code': 'EVENT_REQUIRED', 'detail': 'Choose a study.'}, status=status.HTTP_400_BAD_REQUEST)


class StudyAnalysisView(APIView):
    permission_area = 'reports'

    def get(self, request):
        params = request.query_params
        event = _event(params)
        if event is None:
            return _missing_event()
        stem = safe_name(event.name, 'study')
        download = params.get('download')
        if download == 'progress':
            return _csv(f"progress_{stem}.csv", PROGRESS_HEADER, progress_rows(progress(event, params)), params)
        condition = _question_condition(request)
        subject_forms = 'subjectprofile' not in hidden_form_tables(request.user)
        questions = question_stats(filter_sessions(params), condition, subject_forms)
        if download == 'questions':
            return _csv(f"questions_{stem}.csv", QUESTION_HEADER, question_rows(questions), params)
        return Response({'event': {'id': event.id, 'name': event.name}, 'progress': progress(event, params),
                         'questions': questions})


class AnalysisBandsView(APIView):
    permission_area = 'reports'

    def get(self, request):
        return Response(bands_in_use())


class BiosignalAnalysisView(APIView):
    permission_area = 'reports'

    def get(self, request):
        params = request.query_params
        event = _event(params)
        if event is None:
            return _missing_event()
        try:
            channel = max(0, int(params.get('channel') or 0))
        except ValueError:
            return Response({'error_code': 'BAD_PARAMETER', 'detail': 'channel must be a number.'},
                            status=status.HTTP_400_BAD_REQUEST)
        measure = params.get('measure') or 'mean'
        band = params.get('band') or 'alpha'
        if measure not in ('mean', 'band', 'bands'):
            return Response({'error_code': 'BAD_PARAMETER', 'detail': 'unknown measure or band.'},
                            status=status.HTTP_400_BAD_REQUEST)
        in_use = bands_in_use()
        if measure == 'band' and band not in [entry['key'] for entry in in_use['bands']]:
            return Response({'error_code': 'UNKNOWN_BAND',
                             'detail': 'This frequency band does not exist any more. Please choose another one.'},
                            status=status.HTTP_400_BAD_REQUEST)
        own_bands = in_use['bands'] if in_use['custom'] else None
        relative = str(params.get('relative', '1')).lower() not in ('0', 'false', 'no')
        condition = id_param(params, 'condition_question') or None
        try:
            exclude = exclusion(params.get('exclude'), params.get('exclude_buffer'))
        except XdfError as exc:
            return Response({'error_code': 'BAD_PARAMETER', 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        try:
            data = biosignal_segments(study_sessions(params), params.get('stream_type') or '', channel,
                                      measure=measure, band=band, relative=relative, condition_question=condition,
                                      bands=own_bands, exclude=exclude)
        except BandPowerError as exc:
            return Response({'error_code': exc.code, 'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        data['bands'] = in_use['bands']
        data['custom_bands'] = in_use['custom']
        if params.get('download'):
            stem = safe_name(f"{safe_name(event.name, 'study')}_{data['stream_type'] or 'stream'}_{data['measure_name']}",
                             limit=120)
            return _csv(f"biosignals_{stem}.csv", biosignal_header(data), biosignal_rows(data), params)
        return Response(data)
