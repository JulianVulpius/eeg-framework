# Anmeldung mit dem Hochschulkonto (Shibboleth)

Diese Anleitung ist für die IT oder die Person, die den Server betreut. Danach kann sich das Labor mit dem Hochschulkonto anmelden, auch mit dem zweiten Faktor der Hochschule. Die Anmeldung mit Benutzername und Passwort bleibt daneben bestehen.

## So funktioniert es

Vor dem EEG Framework steht ein Webserver mit https, zum Beispiel Apache mit dem Shibboleth Service Provider (`mod_shib`). Er übernimmt die Anmeldung bei der Hochschule und gibt danach nur die Kennung der Person weiter. Das EEG Framework sucht das Konto mit dieser Kennung. Rollen und Rechte vergibt weiter das Labor. Wer im EEG Framework kein Konto hat, erhält keinen Zugang.

Mit SAML selbst hat das EEG Framework nichts zu tun. Deshalb funktioniert derselbe Weg auch mit OpenID Connect (`mod_auth_openidc`) oder Kerberos, solange der Webserver eine Kennung liefert.

## Was Sie brauchen

- eine feste Adresse mit Zertifikat, zum Beispiel `https://eeg.hochschule.de`
- eine Registrierung des Service Providers beim Identity Provider der Hochschule, mit einem Attribut, das jede Person eindeutig benennt (oft `eppn`, zum Beispiel `abc123@hochschule.de`)
- Apache ab 2.4.10 mit `mod_ssl`, `mod_proxy_http`, `mod_headers` und `mod_shib`, am einfachsten auf demselben Rechner wie das EEG Framework

## 1. Webserver einrichten

```apache
<VirtualHost *:443>
    ServerName eeg.hochschule.de
    SSLEngine on
    SSLCertificateFile    /etc/ssl/eeg.crt
    SSLCertificateKeyFile /etc/ssl/eeg.key

    RequestHeader unset X-Remote-User early
    RequestHeader set X-Forwarded-Proto "https"
    ProxyPreserveHost On
    ProxyPass /Shibboleth.sso !
    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/

    <Location /api/auth/sso/>
        AuthType shibboleth
        ShibRequestSetting requireSession 1
        Require valid-user
        RequestHeader set X-Remote-User "expr=%{REMOTE_USER}" "expr=-n %{REMOTE_USER}"
    </Location>
</VirtualHost>
```

Die erste `RequestHeader`-Zeile ist wichtig: Sie löscht einen Header, den jemand selbst mitschickt. Sie gehört in **jeden** `VirtualHost`, der an das EEG Framework weiterleitet. Fehlt sie in einem, kann sich dort jeder als eine andere Person ausgeben.

## 2. EEG Framework einstellen

Tragen Sie Folgendes in die Datei `.env` im Datenordner ein (in einem Projektordner: `backend/.env`):

```
EEG_PUBLIC_URL=https://eeg.hochschule.de
EEG_PROXY_ADDRESSES=127.0.0.1
EEG_SSO_HEADER=X-Remote-User
EEG_SSO_LABEL=Mit Hochschulkonto anmelden
```

| Einstellung | Bedeutung |
| --- | --- |
| `EEG_PUBLIC_URL` | die Adresse, unter der Browser das EEG Framework öffnen |
| `EEG_PROXY_ADDRESSES` | Adressen des Webservers. Nur von dort gilt der Header, und ohne diese Zeile ist die Hochschulanmeldung aus. Mehrere trennen Sie mit Komma |
| `EEG_SSO_HEADER` | Name des Headers mit der Kennung. Ohne diese Zeile ist die Hochschulanmeldung aus |
| `EEG_SSO_LABEL` | Beschriftung des Knopfs auf der Anmeldeseite |
| `EEG_SSO_SECOND_FACTOR=1` | nur setzen, wenn die Hochschule selbst einen zweiten Faktor verlangt. Dann fragt das EEG Framework nicht noch einmal |

Starten Sie das EEG Framework danach neu.

## 3. Konten verbinden

Bearbeiten Sie unter *Verwaltung → Konten & Rollen* das Konto. Tragen Sie bei *Kennung der Hochschulanmeldung* ein, was der Webserver liefert. Ist das Feld leer, gilt der Benutzername. Konten für neue Personen legt das Labor wie bisher an. Das Startpasswort brauchen diese bei der Hochschulanmeldung nicht.

## 4. Prüfen

1. Öffnen Sie `https://eeg.hochschule.de` und klicken Sie auf den neuen Knopf. Nach der Anmeldung bei der Hochschule erscheint die Startseite.
2. Melden Sie sich mit einem Hochschulkonto an, zu dem es im EEG Framework kein Konto gibt. Es muss eine Meldung erscheinen, und Sie dürfen nicht hineinkommen.
3. Im *Protokoll* steht bei der Anmeldung die Adresse des Browsers, nicht die des Webservers.

## Sicherheit

- Von außen darf nur der Webserver erreichbar sein, nicht Port 8000 oder 8002.
- Auf dem Server selbst darf nur arbeiten, wer dort verantwortlich ist. Ein Programm auf demselben Rechner kann den Header selbst setzen.
- Sollen Probanden von außen einen Fragebogen öffnen, das Team aber nicht, legen Sie dafür einen zweiten Servernamen an und leiten ihn auf Port 8002 weiter. Dieser Port ist nur offen, wenn *Eigener Zugang für Probanden* eingeschaltet und das EEG Framework im Labornetz gestartet ist. Tragen Sie bei `EEG_PUBLIC_URL` dann diesen Namen ein, weil die Einladungen ihn verwenden, und den Namen für das Team zusätzlich in `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,eeg.hochschule.de`. Sonst weist das EEG Framework das Team ab.
- Die Regeln der Rollen gelten weiter: *nur aus dem Labornetz* sperrt auch die Hochschulanmeldung von zu Hause.

Geprüft ist dieser Aufbau mit Apache 2.4.58 und einer einfachen Passwortanmeldung anstelle von `mod_shib`. Mit einem echten Identity Provider ist er noch nicht erprobt.
