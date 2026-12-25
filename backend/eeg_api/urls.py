from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views.analysis import AnalysisBandsView, BiosignalAnalysisView, StudyAnalysisView
from .views.analysis_builder import (
    AnalysisAddonViewSet,
    AnalysisRecipeViewSet,
    AnalysisRecordingDataView,
    AnalysisRecordingsView,
    AnalysisTableView,
    PythonPackChangeView,
    PythonPackExportView,
    PythonPackFileView,
    PythonPackNeedsView,
    PythonPackView,
)
from .views.audit_log import AuditLogViewSet
from .views.auth import (
    ChangePasswordView,
    EnrolStatusView,
    EnrolView,
    JoinView,
    KioskExitView,
    KioskStartView,
    LoginCodeView,
    LoginView,
    LogoutView,
    MetaView,
    MeView,
    PinView,
    SetupView,
    SsoView,
    StateView,
    TwoFactorView,
    UserDirectoryView,
    ViewAsView,
)
from .views.backups import (
    BackupDetailView,
    BackupDownloadView,
    BackupListView,
    BackupRestoreCancelView,
    BackupRestoreView,
)
from .views.biosignal import BiosignalStreamViewSet, ModalityViewSet
from .views.category import GenericCategoryViewSet
from .views.client_errors import ClientErrorView
from .views.component import ComponentTypeViewSet, ComponentViewSet
from .views.device import DeviceInstanceViewSet, DeviceModelViewSet
from .views.enrolment import EnrolmentEndView, EnrolmentView, RegistrationView
from .views.event import (
    EventDeviceModelViewSet,
    EventGalleryViewSet,
    EventGroupPageGroupDeviceViewSet,
    EventGroupViewSet,
    EventRoleViewSet,
    EventStaffAssignmentViewSet,
    EventSubjectAssignmentViewSet,
    EventViewSet,
)
from .views.export import SessionExportView
from .views.form_exchange import FormDuplicateView, FormExportView, FormImportView
from .views.imports import ImportTemplateView, ImportUndoView, ImportView
from .views.lab_guides import LabGuideViewSet
from .views.lsl import LslImportView, LslIncomingView, LslMatchView
from .views.mail import MailLogViewSet, MailStatusView, MailTestView
from .views.masterdata import EEGChannelViewSet, FrequencyBandViewSet, LocationViewSet, ManufacturerViewSet
from .views.media import MediaAssetViewSet
from .views.metadata import (
    ContentTypeViewSet,
    EntityMetaDataRegistryViewSet,
    MetaDataDefinitionViewSet,
    MetaDataGroupInstanceViewSet,
    MetaDataGroupViewSet,
    TableFormsExportView,
)
from .views.my_data import MyAnswersView, MyDataView
from .views.page import PageGroupViewSet, PageViewSet
from .views.presentation import PresentationRunViewSet
from .views.preview import PreviewView
from .views.recordings import RecordingViewSet
from .views.server import ServerPrepareView, ServerTestView, ServerView
from .views.session import SessionViewSet
from .views.stimulus import PlaylistViewSet, StimulusViewSet
from .views.subject import SubjectProfileInfoViewSet, SubjectProfileViewSet
from .views.support import DemoDataView, HelpPackageView
from .views.system_settings import RetentionView, SystemSettingsView
from .views.take_home import TakeHomeAnswersView, TakeHomeFilesView, TakeHomeLinksView, TakeHomeOverviewView
from .views.templates import ExperimentTemplatesView, TemplatesView
from .views.test_centre import SystemCheckView, TestCentreOpenView, TestCentreView
from .views.trigger import (
    TriggerDefinitionViewSet,
    TriggerGroupViewSet,
    TriggerHotkeyMappingViewSet,
    TriggerPairViewSet,
)
from .views.tutorial import LearningView, PracticeView, TutorialView
from .views.users import RoleViewSet, UserViewSet

router = DefaultRouter()

router.register(r'category/(?P<table_name>[\w-]+)', GenericCategoryViewSet, basename='generic-category')

router.register(r'locations', LocationViewSet, basename='locations')
router.register(r'manufacturers', ManufacturerViewSet, basename='manufacturer')
router.register(r'eeg-channels', EEGChannelViewSet, basename='eegchannel')
router.register(r'frequency-bands', FrequencyBandViewSet, basename='frequency-bands')

router.register(r'device-models', DeviceModelViewSet, basename='device-models')
router.register(r'device-instances', DeviceInstanceViewSet, basename='device-instances')

router.register(r'sessions', SessionViewSet, basename='sessions')
router.register(r'recordings', RecordingViewSet, basename='recordings')
router.register(r'presentation-runs', PresentationRunViewSet, basename='presentation-runs')
router.register(r'modalities', ModalityViewSet, basename='modalities')
router.register(r'biosignal-streams', BiosignalStreamViewSet, basename='biosignal-streams')
router.register(r'users', UserViewSet, basename='users')
router.register(r'roles', RoleViewSet, basename='roles')
router.register(r'audit-log', AuditLogViewSet, basename='audit-log')
router.register(r'mail-log', MailLogViewSet, basename='mail-log')

router.register(r'triggers/definitions', TriggerDefinitionViewSet, basename='trigger-definitions')
router.register(r'triggers/groups', TriggerGroupViewSet, basename='trigger-groups')
router.register(r'triggers/pairs', TriggerPairViewSet, basename='trigger-pairs')
router.register(r'triggers/hotkeys', TriggerHotkeyMappingViewSet, basename='trigger-hotkeys')
router.register(r'stimuli', StimulusViewSet, basename='stimuli')
router.register(r'playlists', PlaylistViewSet, basename='playlists')

router.register(r'content-types', ContentTypeViewSet, basename='content-types')
router.register(r'metadata/registry', EntityMetaDataRegistryViewSet, basename='metadata-registry')
router.register(r'metadata/definitions', MetaDataDefinitionViewSet, basename='metadata-definitions')
router.register(r'metadata/groups', MetaDataGroupViewSet, basename='metadata-groups')
router.register(r'metadata-instances', MetaDataGroupInstanceViewSet, basename='metadata-instances')

router.register(r'subjects', SubjectProfileViewSet, basename='subjects')
router.register(r'subject-profile-infos', SubjectProfileInfoViewSet, basename='subject-profile-infos')

router.register(r'media/assets', MediaAssetViewSet, basename='media-assets')

router.register(r'component-types', ComponentTypeViewSet, basename='componenttype')
router.register(r'components', ComponentViewSet, basename='components')
router.register(r'pages', PageViewSet, basename='pages')
router.register(r'page-groups', PageGroupViewSet, basename='page-groups')

router.register(r'events', EventViewSet, basename='events')
router.register(r'event-gallery', EventGalleryViewSet, basename='event-gallery')
router.register(r'event-management/roles', EventRoleViewSet, basename='event-roles')
router.register(r'event-management/groups', EventGroupViewSet, basename='event-groups')
router.register(r'event-management/subject-assignments', EventSubjectAssignmentViewSet, basename='event-subject-assignments')
router.register(r'event-management/staff-assignments', EventStaffAssignmentViewSet, basename='event-staff-assignments')
router.register(r'event-management/device-pool', EventDeviceModelViewSet, basename='event-device-pool')
router.register(r'event-management/phase-device-configs', EventGroupPageGroupDeviceViewSet, basename='phase-device-configs')
router.register(r'analysis/recipes', AnalysisRecipeViewSet, basename='analysis-recipes')
router.register(r'analysis/addons', AnalysisAddonViewSet, basename='analysis-addons')
router.register(r'lab-guides', LabGuideViewSet, basename='lab-guides')


urlpatterns = [
    path('export/sessions/', SessionExportView.as_view(), name='export-sessions'),
    path('import/<str:kind>/template/', ImportTemplateView.as_view(), name='import-template'),
    path('import/<str:kind>/undo/', ImportUndoView.as_view(), name='import-undo'),
    path('import/<str:kind>/', ImportView.as_view(), name='import'),
    path('take-home/overview/', TakeHomeOverviewView.as_view(), name='take-home-overview'),
    path('take-home/files/', TakeHomeFilesView.as_view(), name='take-home-files'),
    path('take-home/links/', TakeHomeLinksView.as_view(), name='take-home-links'),
    path('take-home/answers/', TakeHomeAnswersView.as_view(), name='take-home-answers'),
    path('analysis/study/', StudyAnalysisView.as_view(), name='analysis-study'),
    path('analysis/biosignals/', BiosignalAnalysisView.as_view(), name='analysis-biosignals'),
    path('analysis/bands/', AnalysisBandsView.as_view(), name='analysis-bands'),
    path('analysis/table/', AnalysisTableView.as_view(), name='analysis-table'),
    path('analysis/recordings/', AnalysisRecordingsView.as_view(), name='analysis-recordings'),
    path('analysis/recordings/<str:key>/', AnalysisRecordingDataView.as_view(), name='analysis-recording-data'),
    path('analysis/python/', PythonPackView.as_view(), name='analysis-python'),
    path('analysis/python/change/', PythonPackChangeView.as_view(), name='analysis-python-change'),
    path('analysis/python/needs/', PythonPackNeedsView.as_view(), name='analysis-python-needs'),
    path('analysis/python/export/', PythonPackExportView.as_view(), name='analysis-python-export'),
    path('analysis/python/files/<str:name>', PythonPackFileView.as_view(), name='analysis-python-file'),
    path('metadata/table-forms/', TableFormsExportView.as_view(), name='metadata-table-forms'),
    path('metadata/groups/<int:pk>/export/', FormExportView.as_view(), name='metadata-form-export'),
    path('metadata/form-import/', FormImportView.as_view(), name='metadata-form-import'),
    path('metadata/groups/<int:pk>/duplicate/', FormDuplicateView.as_view(), name='metadata-form-duplicate'),
    path('auth/state/', StateView.as_view(), name='auth-state'),
    path('auth/setup/', SetupView.as_view(), name='auth-setup'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/login/code/', LoginCodeView.as_view(), name='auth-login-code'),
    path('auth/sso/', SsoView.as_view(), name='auth-sso'),
    path('auth/join/', JoinView.as_view(), name='auth-join'),
    path('auth/enrol/', EnrolView.as_view(), name='auth-enrol'),
    path('auth/enrol/status/', EnrolStatusView.as_view(), name='auth-enrol-status'),
    path('enrolments/', EnrolmentView.as_view(), name='enrolments'),
    path('enrolments/<int:pk>/end/', EnrolmentEndView.as_view(), name='enrolment-end'),
    path('registrations/', RegistrationView.as_view(), name='registrations'),
    path('auth/two-factor/', TwoFactorView.as_view(), name='auth-two-factor'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),
    path('auth/pin/', PinView.as_view(), name='auth-pin'),
    path('auth/meta/', MetaView.as_view(), name='auth-meta'),
    path('auth/kiosk/start/', KioskStartView.as_view(), name='auth-kiosk-start'),
    path('auth/kiosk/exit/', KioskExitView.as_view(), name='auth-kiosk-exit'),
    path('auth/view-as/', ViewAsView.as_view(), name='auth-view-as'),
    path('auth/directory/', UserDirectoryView.as_view(), name='auth-directory'),
    path('my/data/', MyDataView.as_view(), name='my-data'),
    path('mail/status/', MailStatusView.as_view(), name='mail-status'),
    path('mail/test/', MailTestView.as_view(), name='mail-test'),
    path('lsl/incoming/', LslIncomingView.as_view(), name='lsl-incoming'),
    path('lsl/match/', LslMatchView.as_view(), name='lsl-match'),
    path('lsl/import/', LslImportView.as_view(), name='lsl-import'),
    path('admin/settings/', SystemSettingsView.as_view(), name='system-settings'),
    path('admin/retention/', RetentionView.as_view(), name='retention'),
    path('admin/test-centre/', TestCentreView.as_view(), name='test-centre'),
    path('admin/test-centre/open/', TestCentreOpenView.as_view(), name='test-centre-open'),
    path('admin/test-centre/check/', SystemCheckView.as_view(), name='system-check'),
    path('admin/help-package/', HelpPackageView.as_view(), name='help-package'),
    path('admin/demo-data/', DemoDataView.as_view(), name='demo-data'),
    path('admin/server/', ServerView.as_view(), name='server'),
    path('admin/server/test/', ServerTestView.as_view(), name='server-test'),
    path('admin/server/prepare/', ServerPrepareView.as_view(), name='server-prepare'),
    path('admin/backups/', BackupListView.as_view(), name='backups'),
    path('admin/backups/restore/', BackupRestoreCancelView.as_view(), name='backup-restore-cancel'),
    path('admin/backups/<str:name>/', BackupDetailView.as_view(), name='backup-detail'),
    path('admin/backups/<str:name>/download/', BackupDownloadView.as_view(), name='backup-download'),
    path('admin/backups/<str:name>/restore/', BackupRestoreView.as_view(), name='backup-restore'),
    path('my/sessions/<int:pk>/answers/', MyAnswersView.as_view(), name='my-answers'),
    path('tutorial/', TutorialView.as_view(), name='tutorial'),
    path('tutorial/practice/', PracticeView.as_view(), name='tutorial-practice'),
    path('tutorial/learning/', LearningView.as_view(), name='tutorial-learning'),
    path('preview/', PreviewView.as_view(), name='preview'),
    path('templates/', TemplatesView.as_view(), name='templates'),
    path('templates/experiments/', ExperimentTemplatesView.as_view(), name='template-experiments'),
    path('client-errors/', ClientErrorView.as_view(), name='client-errors'),
    path('', include(router.urls)),
]
