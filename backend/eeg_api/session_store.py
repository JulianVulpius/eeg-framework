from django.contrib.sessions.backends.base import UpdateError
from django.contrib.sessions.backends.db import SessionStore as DatabaseStore
from django.db import DatabaseError


class SessionStore(DatabaseStore):

    def save(self, must_create=False):
        if must_create or self.modified or self.session_key is None:
            return super().save(must_create)
        try:
            kept = self.model.objects.filter(session_key=self.session_key).update(expire_date=self.get_expiry_date())
        except DatabaseError as exc:
            raise UpdateError from exc
        if not kept:
            raise UpdateError
