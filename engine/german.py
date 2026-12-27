from __future__ import annotations

import json
import re

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

GERMAN = {
    "only the EEG framework frontend on this computer": "Das geht nur in der App auf diesem Rechner",
    "only the EEG framework frontend on this computer (status pages: also in the lab network, start.bat lan)":
        "Das geht nur in der App auf diesem Rechner (die Statusseiten auch im Labornetz, start.bat lan)",
    "switched off (ENGINE_LSL=0)": "ausgeschaltet (ENGINE_LSL=0)",
    "LSL is not available: {0}": "LSL ist nicht verfügbar: {0}",
    "LSL is not available ({0})": "LSL ist nicht verfügbar ({0})",
    "LSL is not available on this computer ({0})": "LSL ist auf diesem Rechner nicht verfügbar ({0})",

    "mode must be 'local' or 'lab'": "Der Modus muss „local“ oder „lab“ sein",
    "not a list of computers": "Das ist keine Liste von Rechnern",
    "at most {0} computers": "Höchstens {0} Rechner",
    "1-80 characters": "1 bis 80 Zeichen",
    "not an address or host name": "Das ist keine Adresse und kein Rechnername",
    "not an address or host name: {0}": "Das ist keine Adresse und kein Rechnername: {0}",
    "no address": "Die Adresse fehlt",
    "port 1-65535": "Der Port muss zwischen 1 und 65535 liegen",
    "not a path": "Das ist kein Pfad",

    "recording folder: {0}": "Aufnahmeordner: {0}",
    "a recording is already running: {0}": "Es läuft schon eine Aufnahme: {0}",
    "folder and file name must not contain { or }": "Ordner und Dateiname dürfen { und } nicht enthalten",
    "LabRecorder not reachable on {0}:{1} ({2}). Is it running with 'EnableRCS' ticked?":
        "LabRecorder antwortet nicht auf {0}:{1} ({2}). Läuft das Programm, und ist dort „EnableRCS“ angehakt?",
    "LabRecorder could not be started: {0}": "LabRecorder ließ sich nicht starten: {0}",
    "LabRecorder runs on another computer. Start it there": "LabRecorder läuft auf einem anderen Rechner. Bitte dort starten",
    "LabRecorder was not found on this computer": "LabRecorder wurde auf diesem Rechner nicht gefunden",

    "unknown source '{0}'": "Unbekannte Quelle „{0}“",
    "choose a stream": "Bitte einen Stream wählen",
    "this source is already running": "Diese Quelle läuft schon",
    "this source is not running": "Diese Quelle läuft nicht",
    "the source stopped": "Die Quelle hat aufgehört zu senden",
    "the source did not describe its stream": "Die Quelle hat ihren Stream nicht beschrieben",
    "stream not visible (any more): refresh the list, is the device app running?":
        "Der Stream ist nicht (mehr) zu sehen. Bitte die Liste aktualisieren und prüfen, ob die App des Geräts läuft",
    "no matching LSL stream found. Is the device app streaming?":
        "Kein passender LSL-Stream gefunden. Sendet die App des Geräts?",
    "{0}: not a number": "{0}: keine Zahl",
    "{0}: from {1} to {2}": "{0}: von {1} bis {2}",
    "{0}: invalid choice": "{0}: ungültige Auswahl",
    "1-16 channels": "1 bis 16 Kanäle",
    "the smartwatch bridge is not running with a pairing code": "Die Verbindung zur Smartwatch läuft gerade ohne Kopplungscode",
    "the package “bleak” is missing (in the folder engine: venv\\Scripts\\python.exe -m pip install bleak): {0}":
        "Das Paket „bleak“ fehlt (im Ordner engine: venv\\Scripts\\python.exe -m pip install bleak): {0}",
    "no device with the heart rate profile found. Switch on “Broadcast heart rate” on the watch or choose the device in the list":
        "Kein Gerät mit Herzfrequenzprofil gefunden. Bitte an der Uhr „Herzfrequenz senden“ einschalten oder das Gerät in der "
        "Liste wählen",
    "device {0} not found. Is “Broadcast heart rate” switched on and the device nearby?":
        "Gerät {0} nicht gefunden. Ist „Herzfrequenz senden“ eingeschaltet und das Gerät in der Nähe?",

    "Test signal (no device)": "Testsignal (ohne Gerät)",
    "Artificial signal: a 10 Hz sine (alpha), a 1 Hz sine and noise. To try out the live view, LabRecorder and the XDF import "
    "without a device.":
        "Künstliches Signal: 10-Hz-Sinus (Alpha), 1-Hz-Sinus und Rauschen. Zum Ausprobieren von Live-Ansicht, LabRecorder und "
        "XDF-Import ohne Gerät.",
    "Sampling rate (Hz)": "Abtastrate (Hz)",
    "Channels": "Kanäle",
    "LSL stream": "LSL-Stream",
    "g.tec Unicorn EEG (through Unicorn LSL)": "g.tec Unicorn EEG (über Unicorn LSL)",
    "Reads the LSL stream of the app “Unicorn LSL” (Unicorn Suite) for the live view. "
    "LabRecorder records this stream directly.":
        "Liest den LSL-Stream der App „Unicorn LSL“ (Unicorn Suite) für die Live-Ansicht. "
        "Aufgezeichnet wird dieser Stream direkt von LabRecorder.",
    "Shows a visible LSL stream in the live view. LabRecorder records this stream directly.":
        "Zeigt einen sichtbaren LSL-Stream in der Live-Ansicht. Aufgezeichnet wird dieser Stream direkt von LabRecorder.",
    "Heart rate over Bluetooth (watch or chest strap)": "Herzfrequenz über Bluetooth (Uhr oder Brustgurt)",
    "Connects directly to a watch or chest strap that sends the heart rate with the standard Bluetooth profile (e.g. Garmin "
    "“Broadcast heart rate”, Polar, chest straps). With RR intervals for the heart rate variability if the device sends them.":
        "Verbindet sich direkt mit einer Uhr oder einem Brustgurt, die die Herzfrequenz über das Bluetooth-Standardprofil senden "
        "(z. B. Garmin „Herzfrequenz senden“, Polar, Brustgurte). Mit RR-Intervallen für die Herzratenvariabilität, falls das "
        "Gerät sie sendet.",
    "Device": "Gerät",
    "RR intervals": "RR-Intervalle",
    "record (if the device sends them)": "aufzeichnen (falls das Gerät sie sendet)",
    "heart rate only": "nur Herzfrequenz",
    "Smartwatch (through the engine)": "Smartwatch (über die Engine)",
    "A watch or phone app sends values to the engine over WebSocket (/ws/biomarker or /ws/heartrate). "
    "The engine turns them into an LSL stream that LabRecorder records too.":
        "Eine Uhr oder Handy-App sendet Werte per WebSocket an die Engine (/ws/biomarker oder /ws/heartrate). Die Engine macht "
        "daraus einen LSL-Stream, den LabRecorder mit aufzeichnet.",
    "Stream name": "Streamname",
    "Channels (separated by commas)": "Kanäle (durch Komma getrennt)",
    "Unit": "Einheit",
    "LSL type": "LSL-Typ",
    "Require a pairing code": "Kopplungscode verlangen",
    "No, every device in the network may send": "Nein, jedes Gerät im Netz darf senden",
    "Yes, the device has to send the six-digit code": "Ja, das Gerät muss den sechsstelligen Code senden",
}

TEXT_FIELDS = {"label", "description", "detail", "error", "last_error", "missing"}
_PLACE = re.compile(r"\{\d\}")


def _pattern(english: str) -> re.Pattern:
    return re.compile("(.*?)".join(re.escape(part) for part in _PLACE.split(english)), re.DOTALL)


_TEMPLATES = [(_pattern(english), german) for english, german in GERMAN.items() if _PLACE.search(english)]


def german_text(text: str) -> str:
    if text in GERMAN:
        return GERMAN[text]
    for pattern, german in _TEMPLATES:
        if found := pattern.fullmatch(text):
            return _PLACE.sub(lambda place: german_text(found[int(place[0][1]) + 1]), german)
    return text


def in_german(data, is_text=False):
    if isinstance(data, str) and is_text:
        return german_text(data)
    if isinstance(data, list):
        return [in_german(item, is_text) for item in data]
    if isinstance(data, dict):
        return {key: in_german(value, is_text or key in TEXT_FIELDS) for key, value in data.items()}
    return data


class TranslatedRoute(APIRoute):

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def answer(request):
            if not request.headers.get("accept-language", "").lower().startswith("de"):
                return await handler(request)
            try:
                response = await handler(request)
            except HTTPException as problem:
                raise HTTPException(problem.status_code, in_german(problem.detail, is_text=True)) from problem
            return JSONResponse(in_german(json.loads(response.body)), response.status_code)

        return answer
