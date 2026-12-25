from django.db import transaction

from eeg_api.services.imports.import_result import Row
from eeg_api.services.imports.import_undo import Record


class TableImport:

    def __init__(self, request, table, columns, result):
        self.request, self.table, self.columns, self.result = request, table, columns, result
        self.line_of = {}
        self.plans = []

    def run(self):
        for line, values in self.table.rows:
            self.read(Row(line, values, self.columns))
        self.finish_reading()
        if self.plans and not self.result.dry_run:
            self._save()
        return self.result

    def read(self, row):
        raise NotImplementedError

    def finish_reading(self):
        pass

    def save_plan(self, plan, record):
        raise NotImplementedError

    def _save(self):
        record = Record()
        with transaction.atomic():
            for plan in self.plans:
                self.save_plan(plan, record)
        self.result.undo = record.token(self.request.user, self.result.kind)
        self.result.log(self.request)
