import ast
import re
import unittest
from collections import defaultdict
from pathlib import Path
from unittest import mock

import engine_test_env  # noqa: F401
import lsl_api
import lsl_support
from german import GERMAN, german_text
from sources import REGISTRY, ble_heartrate
from test_lab_network_routes import LAPTOP, http

ENGINE = Path(__file__).resolve().parent.parent
SHOWN_ERRORS = {"HTTPException", "LabRecorderError", "RuntimeError", "SourceError", "ValueError"}
NEVER_SHOWN = {"a command must be one line", "heart rate measurement too short", "one timestamp per sample", "{0}: {1}"}
ONLY_READABLE_AS_F_STRING = "please write an f-string, so that this check can read the text:"
SAME_IN_BOTH = {"LSL", "HeartRate", "PPG", "EDA", "ECG", "Other"}


def is_filled_in_later(node):
    uses_percent = isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
    return uses_percent or isinstance(node, ast.Call) and ast.unparse(node.func).endswith(".format")


def given_to_names(tree):
    given = defaultdict(list)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                given[ast.unparse(target)].append(node.value)
    return given


def texts_in(node, given):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if is_filled_in_later(node):
        return [f"{ONLY_READABLE_AS_F_STRING} {ast.unparse(node)}"]
    if isinstance(node, ast.BinOp) and isinstance(node.left, ast.Constant):
        return [f"{node.left.value}{{0}}"]
    if isinstance(node, ast.IfExp):
        return texts_in(node.body, given) + texts_in(node.orelse, given)
    if isinstance(node, ast.Name):
        return [text for value in given.get(node.id, ()) for text in texts_in(value, {**given, node.id: []})]
    if isinstance(node, ast.JoinedStr):
        places = iter(range(9))
        return ["".join(part.value if isinstance(part, ast.Constant) else f"{{{next(places)}}}" for part in node.values)]
    return []


def raised_texts():
    for path in [*ENGINE.glob("*.py"), *(ENGINE / "sources").glob("[a-z]*.py")]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        given = given_to_names(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and ast.unparse(node.func) in SHOWN_ERRORS:
                for value in [*node.args, *(word.value for word in node.keywords if word.arg == "detail")]:
                    yield from texts_in(value, given)


def returned_texts():
    yield from ("switched off (ENGINE_LSL=0)", "no address", "the source stopped")
    with mock.patch.object(ble_heartrate, "bleak", None), mock.patch.object(ble_heartrate, "BLEAK_ERROR", "{0}"):
        yield ble_heartrate.BleHeartRateSource.requirement_error()


def source_texts():
    for source in REGISTRY.values():
        yield from (source.label, source.description)
        for field in source.config_fields:
            yield from (entry["label"] for entry in (field, *field.get("options", ())))


class GermanTextTests(unittest.TestCase):

    def test_every_text_of_the_engine_has_a_german_one(self):
        texts = {*raised_texts(), *source_texts(), *returned_texts()}
        self.assertGreater(len(texts), 50)
        self.assertEqual(sorted(texts - set(GERMAN) - NEVER_SHOWN - SAME_IN_BOTH), [])
        self.assertEqual(sorted(set(GERMAN) - texts), [], "Diese deutschen Texte gehören zu keinem mehr")

    def test_both_languages_name_the_same_places(self):
        for english, german in GERMAN.items():
            self.assertEqual(sorted(re.findall(r"\{\d\}", english)), sorted(re.findall(r"\{\d\}", german)), english)

    def test_the_parts_that_change_are_translated_too(self):
        self.assertEqual(german_text("Channels: from 1 to 32"), "Kanäle: von 1 bis 32")
        self.assertEqual(german_text("LSL is not available (switched off (ENGINE_LSL=0))"),
                         "LSL ist nicht verfügbar (ausgeschaltet (ENGINE_LSL=0))")
        self.assertEqual(german_text("OSError: disk full"), "OSError: disk full")


class LanguageOfTheAnswerTests(unittest.TestCase):

    def test_the_app_decides_the_language(self):
        for language, label in (("de", "Testsignal (ohne Gerät)"), ("en", "Test signal (no device)")):
            _status, answer = http("GET", "/sources", *LAPTOP, language=language)
            self.assertIn(label, [source["label"] for source in answer["sources"]])

    def test_errors_follow_too(self):
        for language, text in (("de", "Der Port muss zwischen 1 und 65535 liegen"), ("en", "port 1-65535")):
            status, answer = http("PUT", "/lsl/settings", *LAPTOP, language=language, body={"labrecorder_port": 0})
            self.assertEqual((status, answer), (400, {"detail": {"errors": {"labrecorder_port": text}}}))
        status, answer = http("POST", "/sources/smartwatch/stop", *LAPTOP, language="de")
        self.assertEqual((status, answer), (409, {"detail": "Diese Quelle läuft nicht"}))

    def test_what_somebody_typed_stays(self):
        settings = {**lsl_support.load_settings(), "marker_stream_name": "Unit"}
        with mock.patch.object(lsl_api.lsl_support, "load_settings", return_value=settings):
            _status, answer = http("GET", "/lsl/status", *LAPTOP, language="de")
        self.assertEqual(answer["settings"]["marker_stream_name"], "Unit")


if __name__ == "__main__":
    unittest.main()
