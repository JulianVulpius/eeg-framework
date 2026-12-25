from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import ProtectedError, Q

from eeg_api.models import (
    AnalysisAddon, AnalysisRecipe, Component, EntityMetaDataRegistry, Event, Location, MetaDataDefinition,
    MetaDataGroup, MetaDataGroupCategory, MetaDataGroupInstance, Page, PageGroup, Playlist, PresentationRun, Role,
    Session, Stimulus, SubjectProfile,
)
from eeg_api.permissions import is_admin, user_can

PREFIXES = ('lernpfad', 'learning path')
SUBJECT_PREFIX = 'LP-'
MAX_DONE = 60


def tutorial_state(profile):
    state = profile.tutorial or {}
    return {'done': [tour for tour in state.get('done') or [] if isinstance(tour, str)][:MAX_DONE],
            'dismissed': bool(state.get('dismissed')), 'welcome_seen': bool(state.get('welcome_seen')),
            'help_hint_seen': bool(state.get('help_hint_seen'))}


def _named(field='name'):
    query = Q()
    for prefix in PREFIXES:
        query |= Q(**{f'{field}__istartswith': prefix})
    return query


def entries(user):
    studies = Event.objects.filter(_named(), created_by=user, is_practice=False)
    subjects = SubjectProfile.objects.filter(created_by=user, identifier__istartswith=SUBJECT_PREFIX)
    found = {
        'sessions': Session.objects.filter(Q(phase__event_group__event__in=studies) | Q(subject__in=subjects)).distinct(),
        'studies': studies,
        'appointments': PageGroup.objects.filter(_named(), created_by=user),
        'pages': Page.objects.filter(_named(), created_by=user),
        'components': Component.objects.filter(_named(), created_by=user),
        'forms': MetaDataGroup.objects.filter(_named(), created_by=user),
        'questions': MetaDataDefinition.objects.filter(_named(), created_by=user),
        'subjects': subjects,
        'roles': (Role.objects.filter(_named(), is_admin=False, profiles__isnull=True)
                  if is_admin(user) else Role.objects.none()),
    }
    playlists = Playlist.objects.filter(_named(), created_by=user)
    subject_type = ContentType.objects.get_for_model(SubjectProfile)
    form_categories = (MetaDataGroupCategory.objects.filter(_named()) if user_can(user, 'categories', 'edit')
                       else MetaDataGroupCategory.objects.none())
    found = {
        'sessions': found['sessions'],
        'runs': PresentationRun.objects.filter(created_by=user, playlist__in=playlists, session__isnull=True),
        'additional': MetaDataGroupInstance.objects.filter(created_by=user, content_type=subject_type,
                                                           object_id__in=subjects.values_list('id', flat=True)),
        **{key: found[key] for key in ('studies', 'appointments', 'pages', 'components')},
        'registry': EntityMetaDataRegistry.objects.filter(created_by=user, allowed_category__in=form_categories),
        **{key: found[key] for key in ('forms', 'questions', 'subjects')},
        'playlists': playlists,
        'stimuli': Stimulus.objects.filter(_named(), created_by=user),
        'form_categories': form_categories,
        'locations': (Location.objects.filter(_named(), events__isnull=True)
                      if user_can(user, 'masterdata', 'edit') else Location.objects.none()),
        'analyses': AnalysisRecipe.objects.filter(_named(), created_by=user),
        'addons': AnalysisAddon.objects.filter(_named(), created_by=user),
        'roles': found['roles'],
    }
    return found


def _kept_back(kind, obj, found):
    if kind == 'forms':
        return Component.objects.filter(parameter__metadata_group_id=obj.id).exclude(pk__in=found['components']).exists()
    if kind == 'stimuli':
        return obj.playliststimulus_set.exclude(playlist__in=found['playlists']).exists()
    if kind == 'form_categories':
        return (MetaDataGroup.objects.filter(category=obj).exists()
                or EntityMetaDataRegistry.objects.filter(allowed_category=obj).exclude(pk__in=found['registry']).exists())
    if kind == 'locations':
        return Session.objects.filter(location=obj).exists()
    return False


def preview(user):
    counts = {kind: queryset.count() for kind, queryset in entries(user).items()}
    return {'counts': counts, 'total': sum(counts.values())}


def remove(user):
    deleted, kept = 0, []
    with transaction.atomic():
        for kind in list(entries(user)):
            found = entries(user)
            for obj in list(found[kind]):
                if _kept_back(kind, obj, found):
                    kept.append(f"{obj._meta.verbose_name} „{obj}“")
                    continue
                try:
                    with transaction.atomic():
                        obj.delete()
                    deleted += 1
                except ProtectedError:
                    kept.append(f"{obj._meta.verbose_name} „{obj}“")
    return deleted, kept
