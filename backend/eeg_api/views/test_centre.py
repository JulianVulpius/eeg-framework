from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from eeg_api.models import SystemSettings
from eeg_api.services.system import system_check, test_centre


def _refuse(code, text, http=status.HTTP_403_FORBIDDEN):
    return Response({'error_code': code, 'detail': text}, status=http)


class TestCentreView(APIView):
    permission_area = 'test_centre'

    def get(self, request):
        return Response(test_centre.state(request))


class TestCentreOpenView(APIView):
    permission_area = 'test_centre'

    def post(self, request):
        if not test_centre.is_this_computer(request):
            return _refuse('THIS_COMPUTER_ONLY', 'The tests can only be started at the computer the EEG Framework runs on.')
        available, reason = test_centre.availability()
        if not available:
            return _refuse('NO_TESTS_HERE', 'This copy contains no tests. They belong to the project folder.',
                           status.HTTP_409_CONFLICT)
        url, own_window = test_centre.open_page()
        if not url:
            return _refuse('TEST_PAGE_FAILED', 'The test page did not start.', status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({'url': url, 'window': own_window})


class SystemCheckView(APIView):
    permission_area = 'test_centre'

    def get(self, request):
        return Response(system_check.run(SystemSettings.load().hidden_modules or []))
