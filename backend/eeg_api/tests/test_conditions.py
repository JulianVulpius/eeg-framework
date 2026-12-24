import json
from pathlib import Path

from django.test import SimpleTestCase

from eeg_api.services.conditions import shown_questions

CASES = json.loads((Path(__file__).parent / 'golden' / 'conditions.json').read_text(encoding='utf-8'))['cases']


def as_stored(answer):
    if isinstance(answer, str):
        return answer
    return json.dumps(answer, ensure_ascii=False)


class SharedConditionTests(SimpleTestCase):

    def test_the_server_asks_the_same_questions_as_app_and_file_for_home(self):
        self.assertGreater(len(CASES), 20)
        for case in CASES:
            answers = {'as entered': case['answers'], 'as stored': {key: as_stored(value) for key, value in case['answers'].items()}}
            for kind, given in answers.items():
                with self.subTest(case['name'], answers=kind):
                    self.assertEqual(sorted(shown_questions(case['questions'], given)), case['shown'])
