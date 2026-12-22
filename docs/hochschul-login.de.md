# Anmeldung mit dem Hochschul-Konto (Shibboleth)

Für die IT oder die Person, die den Server betreut. Das Labor meldet sich danach mit dem Konto der Hochschule an, auf Wunsch mit deren zweitem Faktor. Konten mit Benutzername und Passwort bleiben daneben bestehen.

## So funktioniert es

Vor dem EEG Framework steht ein Webserver mit https, zum Beispiel Apache mit dem Shibboleth Service Provider (`mod_shib`). Er übernimmt die Anmeldung bei der Hochschule und gibt danach nur die Kennung der Person weiter. Das EEG Framework sucht das Konto mit dieser Kennung. Rollen und Rechte vergibt weiter das Labor; wer kein Konto hat, kommt nicht hinein.

Mit SAML selbst hat das EEG Framework nichts zu tun. Deshalb geht derselbe Weg auch mit OpenID Connect (`mod_auth_openidc`) oder Kerberos, solange der Webserver eine Kennung liefert.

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

Die erste `RequestHeader`-Zeile ist wichtig: Sie löscht einen Header, den jemand im Browser selbst mitschickt.

## 2. EEG Framework einstellen

In die Datei `.env` im Datenordner:

```
EEG_PUBLIC_URL=https://eeg.hochschule.de
EEG_PROXY_ADDRESSES=127.0.0.1
EEG_SSO_HEADER=X-Remote-User
EEG_SSO_LABEL=Mit Hochschul-Konto anmelden
```

| Einstellung | Bedeutung |
| --- | --- |
| `EEG_PUBLIC_URL` | die Adresse, unter der Browser das EEG Framework öffnen |
| `EEG_PROXY_ADDRESSES` | Adressen des Webservers; nur von dort gilt der Header. Mehrere mit Komma |
| `EEG_SSO_HEADER` | Name des Headers mit der Kennung. Ohne diese Zeile ist die Hochschul-Anmeldung aus |
| `EEG_SSO_LABEL` | Beschriftung des Knopfs auf der Anmeldeseite |
| `EEG_SSO_SECOND_FACTOR=1` | nur setzen, wenn die Hochschule selbst einen zweiten Faktor verlangt. Dann fragt das EEG Framework nicht noch einmal |

Danach neu starten.

## 3. Konten verbinden

*Verwaltung → Konten & Rollen*, Konto bearbeiten: Unter *Kennung der Hochschul-Anmeldung* steht, was der Webserver liefert. Ist das Feld leer, gilt der Benutzername. Neue Personen legt das Labor wie bisher an; das Startpasswort brauchen sie bei der Hochschul-Anmeldung nicht.

## 4. Prüfen

1. `https://eeg.hochschule.de` öffnen und den neuen Knopf wählen. Nach der Anmeldung bei der Hochschule erscheint die Startseite.
2. Mit einem Hochschul-Konto ohne Konto im EEG Framework anmelden. Es kommt eine Meldung, kein Zugang.
3. Im *Protokoll* steht bei der Anmeldung die Adresse des Browsers, nicht die des Webservers.

## Sicherheit

- Port 8000 darf von außen nicht erreichbar sein, nur der Webserver.
- Sollen Teilnehmer von außen einen Fragebogen öffnen, das Team aber nicht, legen Sie dafür einen zweiten Namen an und leiten ihn auf Port 8002 weiter (*Eigener Eingang für Teilnehmer*). `EEG_PUBLIC_URL` steht dann auf diesem Namen, weil die Einladungen ihn verwenden.
- Die Regeln der Rollen gelten weiter: *nur aus dem Labornetz* sperrt auch die Hochschul-Anmeldung von zu Hause.

Geprüft ist dieser Aufbau mit Apache 2.4.58 und einer einfachen Passwort-Anmeldung an Stelle von `mod_shib`. Mit einem echten Identity Provider ist er noch nicht erprobt.
