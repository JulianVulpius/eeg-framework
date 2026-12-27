from __future__ import annotations

from collections import Counter

from django.contrib.contenttypes.models import ContentType
from django.core import signing
from django.db import transaction

from eeg_api.models import EventSubjectAssignment, MetaDataGroupInstance, MetaDataValue, Session, SubjectProfile
from eeg_api.permissions import MODEL_AREAS, can_in_scope, may_edit_session, own_row_allowed, scope_of, user_can
from eeg_api.services.accounts.audit_log import log_action
from eeg_api.services.coded_error import CodedError

SALT = 'import-undo'
MAX_AGE = 24 * 60 * 60
MAX_TOKEN = 1_500_000
MAX_NAMES = 20
UNDO_FIELDS = ('gender', 'birthday', 'firstname', 'lastname')


class UndoError(CodedError):
    pass


class Record:

    def __init__(self):
        self.values, self.notes, self.fields = [], [], []
        self.sessions, self.subjects, self.assignments, self.moved = [], [], [], []

    def saved(self, instance, to_save):
        self.values += [[instance.pk, entry['definition'], entry.get('old', ''), entry['value']] for entry in to_save]

    def token(self, user, kind):
        data = {'user': user.pk, 'kind': kind, **vars(self)}
        if not any(vars(self).values()):
            return ''
        token = signing.dumps(data, salt=SALT, compress=True)
        return token if len(token) <= MAX_TOKEN else ''


def _plain(value):
    return value.isoformat() if hasattr(value, 'isoformat') else (value or '')


def field_values(subject, fields):
    return {field: _plain(getattr(subject, field)) for field in fields}


def _allowed(user, obj):
    if obj is None:
        return False
    area = MODEL_AREAS.get(obj._meta.model_name, 'metadata')
    return can_in_scope(user, area, 'edit', scope_of(obj)) and own_row_allowed(user, obj, 'edit')


def _in_use(obj, apart=()):
    for relation in obj._meta.related_objects:
        rows = relation.related_model._base_manager.filter(**{relation.field.name: obj})
        if relation.related_model in apart:
            rows = rows.exclude(pk__in=apart[relation.related_model])
        if rows.exists():
            return True
    content_type = ContentType.objects.get_for_model(obj)
    return MetaDataGroupInstance.objects.filter(content_type=content_type, object_id=obj.pk).exists()


class _Undo:

    def __init__(self, user, data):
        self.user, self.data = user, data
        self.done, self.kept, self.names = Counter(), 0, []

    def keep(self, name):
        self.kept += 1
        if name not in self.names and len(self.names) < MAX_NAMES:
            self.names.append(name)

    def values(self):
        entries = self.data['values']
        ids = {instance_id for instance_id, *_rest in entries}
        instances = MetaDataGroupInstance.objects.in_bulk(ids)
        allowed = {pk: _allowed(self.user, instance.parent_entity) for pk, instance in instances.items()}
        stored = {(value.instance_id, value.definition_id): value
                  for value in MetaDataValue.objects.filter(instance_id__in=ids).select_related('definition')}
        for instance_id, definition_id, old, new in entries:
            value = stored.get((instance_id, definition_id))
            if value is None and not old:
                continue
            if value is None or value.value != new or not allowed.get(instance_id):
                self.keep(value.definition.name if value is not None else '?')
                continue
            if old:
                value.value = old
                value.save()
            else:
                value.delete()
            self.done['values'] += 1
        for pk, instance in instances.items():
            if allowed[pk] and not instance.values.exists():
                instance.delete()

    def notes(self):
        for session_id, old, new in self.data['notes']:
            session = Session.objects.select_related('phase__event_group').filter(pk=session_id).first()
            if session is None:
                continue
            if (session.notes or '') != new or not may_edit_session(self.user, session):
                self.keep(f'#{session_id}')
                continue
            session.notes = old
            session.save(update_fields=['notes'])
            self.done['values'] += 1

    def sessions(self):
        for session_id in self.data['sessions']:
            found = Session.objects.select_related('phase__event_group', 'phase__page_group', 'subject')
            session = found.filter(pk=session_id).first()
            if session is None:
                continue
            is_touched = (session.notes or '').strip() or session.take_home or session.finished_at
            if is_touched or not may_edit_session(self.user, session) or _in_use(session):
                self.keep(f'{session.subject.identifier} · {session.phase.page_group.name}')
                continue
            session.delete()
            self.done['sessions'] += 1

    def fields(self):
        for subject_id, field, old, new in self.data['fields']:
            subject = SubjectProfile.objects.filter(pk=subject_id).first()
            if subject is None:
                continue
            if _plain(getattr(subject, field)) != new or not own_row_allowed(self.user, subject, 'edit') or (
                    field != 'gender' and not user_can(self.user, 'personal_data', 'edit')):
                self.keep(subject.identifier)
                continue
            setattr(subject, field, old or None)
            subject.save()
            self.done['values'] += 1

    def assignments(self):
        created = {subject_id for subject_id, _values in self.data['subjects']}
        moved = dict(self.data.get('moved', []))
        for assignment in EventSubjectAssignment.objects.filter(pk__in=[*self.data['assignments'], *moved]).exclude(
                subject_id__in=created).select_related('subject'):
            scope = (assignment.event_id, assignment.group_id)
            used = Session.objects.filter(subject=assignment.subject, phase__event_group__event_id=assignment.event_id).exists()
            regrouped = assignment.pk in moved and moved[assignment.pk] != assignment.group_id
            if used or regrouped or not can_in_scope(self.user, 'studies', 'edit', scope):
                self.keep(assignment.subject.identifier)
                continue
            if assignment.pk in moved:
                assignment.group = None
                assignment.save(update_fields=['group'])
            else:
                assignment.delete()
            self.done['assignments'] += 1

    def subjects(self):
        for subject_id, values in self.data['subjects']:
            subject = SubjectProfile.objects.filter(pk=subject_id).first()
            if subject is None:
                continue
            changed = field_values(subject, UNDO_FIELDS) != values
            if changed or subject.user_id or not own_row_allowed(self.user, subject, 'edit') or _in_use(
                    subject, {EventSubjectAssignment: self.data['assignments']}):
                self.keep(subject.identifier)
                continue
            subject.delete()
            self.done['subjects'] += 1


def undo_import(request, kind, token):
    try:
        data = signing.loads(str(token or ''), salt=SALT, max_age=MAX_AGE)
    except signing.BadSignature:
        data = {}
    if data.get('user') != request.user.pk or data.get('kind') != kind:
        raise UndoError('undo_gone', 'This import can no longer be taken back.')
    undo = _Undo(request.user, data)
    with transaction.atomic():
        undo.values()
        undo.notes()
        undo.sessions()
        undo.fields()
        undo.assignments()
        undo.subjects()
    counts = {name: undo.done.get(name, 0) for name in ('values', 'sessions', 'subjects', 'assignments')}
    log_action(request, 'import', label=f'Import ({kind})', target_type='Import', details={'undone': counts, 'kept': undo.kept})
    return {**counts, 'kept': undo.kept, 'kept_names': undo.names}
