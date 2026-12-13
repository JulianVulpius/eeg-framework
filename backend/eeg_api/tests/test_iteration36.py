from pathlib import Path

from django.conf import settings
from django.test import TestCase

from eeg_api.services.addons import AddonError
from eeg_api.services.analysis_addons import check_analysis_addon

from .test_auth import login, make_user

EXAMPLES = Path(settings.BASE_DIR).parent / 'frontend' / 'src' / 'addons' / 'analysis'
MINIMAL = '''<!DOCTYPE html><html><head><script type="application/json" id="eeg-analysis">
{"name": "Verdoppeln", "kind": "step", "settings": [{"key": "spalte", "label": "Spalte", "type": "column", "numbers": true},
 {"key": "faktor", "label": "Faktor", "type": "number", "default": "2"}]}
</script></head><body><script>eeg.analysis(function (input) { return input.table })</script></body></html>'''


class AnalysisAddonCheckTests(TestCase):

    def test_examples_pass_and_the_manifest_is_read(self):
        labchart = check_analysis_addon((EXAMPLES / 'labchart-text.html').read_text(encoding='utf-8'))
        self.assertEqual((labchart['manifest']['kind'], labchart['manifest']['accept']), ('source', '.txt'))
        self.assertEqual(labchart['notes'], [])
        percent = check_analysis_addon((EXAMPLES / 'percent-of-max.html').read_text(encoding='utf-8'))
        column = percent['manifest']['settings'][0]
        self.assertEqual((column['type'], column['numbers']), ('column', True))
        self.assertTrue(percent['manifest']['settings'][1]['optional'])

    def test_what_cannot_run_is_refused(self):
        for broken, code in ((MINIMAL.replace('eeg-analysis', 'eeg-addon'), 'manifest_missing'),
                             (MINIMAL.replace('"step"', '"magic"'), 'kind_invalid'),
                             (MINIMAL.replace('eeg.analysis(', 'eeg.complete('), 'no_analysis_call'),
                             (MINIMAL.replace('"Verdoppeln"', '""'), 'name_missing')):
            with self.assertRaises(AddonError) as caught:
                check_analysis_addon(broken)
            self.assertEqual(caught.exception.code, code)
        checked = check_analysis_addon(MINIMAL.replace('return input.table', 'fetch("x"); return input.table'))
        self.assertEqual([n['code'] for n in checked['notes']], ['network_used'])
        self.assertEqual(checked['manifest']['settings'][1]['default'], 2.0)


class AnalysisAddonApiTests(TestCase):

    def test_reading_rights_add_only_the_author_deletes(self):
        anna = login(make_user('anna', ['analyst']))
        made = anna.post('/api/analysis/addons/', {'html': MINIMAL}, format='json')
        self.assertEqual(made.status_code, 201, made.data)
        self.assertEqual((made.data['name'], made.data['kind'], made.data['mine']), ('Verdoppeln', 'step', True))
        self.assertEqual(len(made.data['checksum']), 12)
        refused = anna.post('/api/analysis/addons/', {'html': '<html>nichts</html>'}, format='json')
        self.assertEqual(refused.status_code, 400)
        self.assertIn('manifest_missing', str(refused.data))

        ben = login(make_user('ben', ['experimenter']))
        self.assertEqual(len(ben.get('/api/analysis/addons/').data), 1)
        self.assertEqual(ben.delete(f"/api/analysis/addons/{made.data['id']}/").status_code, 403)
        self.assertEqual(anna.delete(f"/api/analysis/addons/{made.data['id']}/").status_code, 204)
        self.assertEqual(login(make_user('carl')).get('/api/analysis/addons/').status_code, 403)
