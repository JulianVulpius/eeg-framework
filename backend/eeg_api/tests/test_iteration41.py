import math

from django.test import SimpleTestCase, TestCase

from eeg_api.models import AnalysisRecipe, FrequencyBand, SystemSettings
from eeg_api.services import eeg_bands, frequency_bands

from .test_auth import login, make_user
from .test_iteration13 import NEEDS_NUMPY, BandPowerApiTests

np = eeg_bands.np


class JoinBlockTests(TestCase):
    def test_a_recipe_with_a_join_block_is_saved(self):
        client = login(make_user('anna', role_keys=['analyst']))
        steps = [{'id': 'a', 'type': 'source', 'kind': 'heartrate'},
                 {'id': 'b', 'type': 'join', 'kind': 'answers', 'on': [{'left': 'session_id', 'right': 'session_id'}], 'how': 'left'},
                 {'id': 'c', 'type': 'chart', 'kind': 'box', 'x': 'group', 'y': 'value'}]
        response = client.post('/api/analysis/recipes/', {'name': 'Puls und Fragebogen', 'steps': steps}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(AnalysisRecipe.objects.get().steps[1]['type'], 'join')
        bad = client.post('/api/analysis/recipes/', {'name': 'x', 'steps': [steps[0], {'type': 'merge'}]}, format='json')
        self.assertEqual(bad.status_code, 400)


class OwnBandsTests(SimpleTestCase):
    def test_keys_and_which_bands_can_be_used(self):
        self.assertEqual([frequency_bands.band_key(name) for name in ('Alpha', ' Low Beta ', 'SMR (12–15 Hz)', 'Müdigkeit', '', '---')],
                         ['alpha', 'low_beta', 'smr_12_15_hz', 'mudigkeit', '', ''])
        bands, left_out = frequency_bands.custom_bands([
            {'name': 'Beta', 'low_hz': 13, 'high_hz': 30}, {'name': 'Alpha', 'low_hz': 8, 'high_hz': 13},
            {'name': 'alpha', 'low_hz': 8, 'high_hz': 12},
            {'name': 'Verkehrt', 'low_hz': 30, 'high_hz': 13}, {'name': 'Zu hoch', 'low_hz': 100, 'high_hz': 900},
            {'name': '', 'low_hz': 1, 'high_hz': 4}, {'name': 'Ohne Zahl', 'low_hz': None, 'high_hz': 4},
        ])
        self.assertEqual(bands, [{'key': 'alpha', 'name': 'Alpha', 'low': 8.0, 'high': 13.0},
                                 {'key': 'beta', 'name': 'Beta', 'low': 13.0, 'high': 30.0}])
        self.assertEqual(left_out, ['alpha', 'Verkehrt', 'Zu hoch', '?', 'Ohne Zahl'])
        many = [{'name': f'B{i}', 'low_hz': i, 'high_hz': i + 1} for i in range(1, 20)]
        bands, left_out = frequency_bands.custom_bands(many)
        self.assertEqual((len(bands), len(left_out)), (frequency_bands.MAX_CUSTOM_BANDS, 19 - frequency_bands.MAX_CUSTOM_BANDS))
        self.assertEqual(frequency_bands.band_tuples(None), frequency_bands.BANDS)

    @NEEDS_NUMPY
    def test_own_bands_may_overlap_and_a_band_above_half_the_sampling_rate_has_no_value(self):
        srate, nperseg = 250.0, 500
        t = np.arange(int(30 * srate)) / srate
        psd, _ = eeg_bands.welch(10 * np.sin(2 * math.pi * 10 * t), srate, nperseg)
        bands = (('theta', 4.0, 8.0), ('alpha', 8.0, 13.0), ('low_alpha', 8.0, 11.0), ('ripple', 100.0, 200.0))
        masks = eeg_bands.band_masks(srate, nperseg, bands)
        self.assertIsNone(masks[3])
        whole = eeg_bands.range_mask(srate, nperseg, bands)
        absolute, relative = eeg_bands.band_values(psd, masks, srate / nperseg, whole)
        self.assertAlmostEqual(absolute[1], 50.0, delta=0.5)
        self.assertAlmostEqual(absolute[2], 50.0, delta=0.5)
        self.assertGreater(relative[1], 0.99)
        self.assertLessEqual(relative[1], 1.0)
        self.assertGreater(relative[2], 0.99)
        self.assertEqual((absolute[3], relative[3]), (None, None))
        self.assertIsNone(eeg_bands.range_mask(100.0, 200, (('ripple', 100.0, 200.0),)))
        classic, share = eeg_bands.band_values(psd, eeg_bands.band_masks(srate, nperseg), srate / nperseg)
        self.assertAlmostEqual(sum(share), 1.0, places=9)
        self.assertAlmostEqual(classic[2], 50.0, delta=0.5)


class BandSettingTests(TestCase):
    def setUp(self):
        self.admin = login(make_user('chef', role_keys=['admin']))
        self.analyst = login(make_user('anna', role_keys=['analyst']))

    def test_the_classic_bands_until_an_administrator_decides(self):
        FrequencyBand.objects.create(name='SMR', low_hz=12, high_hz=15)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['wanted'], [b['key'] for b in data['bands']]),
                         (False, False, ['delta', 'theta', 'alpha', 'beta', 'gamma']))
        self.assertEqual(self.analyst.patch('/api/admin/settings/', {'bands_from_masterdata': True}, format='json').status_code, 403)
        response = self.admin.patch('/api/admin/settings/', {'bands_from_masterdata': True}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(SystemSettings.load().bands_from_masterdata)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['bands']), (True, [{'key': 'smr', 'name': 'SMR', 'low': 12.0, 'high': 15.0}]))
        self.assertEqual(self.admin.get('/api/frequency-bands/in-use/').data['custom'], True)

    def test_switched_on_without_a_usable_band_the_classic_ones_stay(self):
        SystemSettings.objects.update_or_create(pk=1, defaults={'bands_from_masterdata': True})
        FrequencyBand.objects.create(name='Verkehrt', low_hz=30, high_hz=13)
        data = self.analyst.get('/api/analysis/bands/').data
        self.assertEqual((data['custom'], data['wanted'], data['left_out'], len(data['bands'])), (False, True, ['Verkehrt'], 5))


@NEEDS_NUMPY
class OwnBandsApiTests(BandPowerApiTests):

    test_band_power_in_the_viewer = None
    test_band_power_in_the_study_evaluation = None

    def setUp(self):
        super().setUp()
        SystemSettings.objects.update_or_create(pk=1, defaults={'bands_from_masterdata': True})
        FrequencyBand.objects.create(name='Low Alpha', low_hz=8, high_hz=10.5)
        FrequencyBand.objects.create(name='Theta', low_hz=4, high_hz=8)
        FrequencyBand.objects.create(name='Ripple', low_hz=150, high_hz=250)

    def test_viewer_evaluation_and_csv_use_the_own_bands(self):
        response = self.bands()
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['custom_bands'])
        self.assertEqual([(b['key'], b['name']) for b in response.data['bands']],
                         [('theta', 'Theta'), ('low_alpha', 'Low Alpha'), ('ripple', 'Ripple')])
        segment = next(s for s in response.data['segments'] if s['label'] == 'Bild A')
        theta, low_alpha, ripple = segment['relative'][0]
        self.assertGreater(low_alpha, 0.99)
        self.assertLess(theta, 0.01)
        self.assertIsNone(ripple)
        self.assertIn('rel_low_alpha', self.bands(download=1).content.decode('utf-8-sig'))

        params = {'event': self.event.id, 'stream_type': 'EEG', 'measure': 'band', 'band': 'low_alpha'}
        data = self.client.get('/api/analysis/biosignals/', params).data
        self.assertEqual((data['measure_name'], data['custom_bands'], len(data['bands'])), ('low_alpha_rel', True, 3))
        bild = next(s for s in data['summary'] if s['label'] == 'Bild A')
        self.assertGreater(bild['mean'], 0.99)
        gone = self.client.get('/api/analysis/biosignals/', {**params, 'band': 'alpha'}, HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual((gone.status_code, gone.data['error_code']), (400, 'UNKNOWN_BAND'))
        self.assertIn('Frequenzband', gone.data['detail'])

    def test_switched_off_again_the_classic_result_comes_back(self):
        own = self.bands().data
        SystemSettings.objects.filter(pk=1).update(bands_from_masterdata=False)
        classic = self.bands().data
        self.assertFalse(classic['custom_bands'])
        self.assertEqual([b['key'] for b in classic['bands']], ['delta', 'theta', 'alpha', 'beta', 'gamma'])
        self.assertNotEqual(own['segments'], classic['segments'])
