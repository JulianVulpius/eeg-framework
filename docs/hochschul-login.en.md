# Signing in with the university account (Shibboleth)

This guide is for the IT department or the person who looks after the server. Afterwards the lab can sign in with the university account, with the second factor of the university too. Signing in with user name and password stays possible.

## How it works

A web server with https stands in front of the EEG Framework, for example Apache with the Shibboleth Service Provider (`mod_shib`). It handles the sign-in at the university and then passes on only the identifier of the person. The EEG Framework looks for the account with this identifier. The lab still gives roles and rights. Whoever has no account does not get in.

The EEG Framework itself has nothing to do with SAML. The same way therefore works with OpenID Connect (`mod_auth_openidc`) or Kerberos too, as long as the web server supplies an identifier.

## What you need

- a fixed address with a certificate, for example `https://eeg.university.edu`
- a registration of the service provider at the identity provider of the university, with an attribute that names every person uniquely (often `eppn`, for example `abc123@university.edu`)
- Apache 2.4.10 or newer with `mod_ssl`, `mod_proxy_http`, `mod_headers` and `mod_shib`, easiest on the same computer as the EEG Framework

## 1. Set up the web server

```apache
<VirtualHost *:443>
    ServerName eeg.university.edu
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

The first `RequestHeader` line matters: it removes a header that somebody sends along. It belongs in **every** `VirtualHost` that forwards to the EEG Framework. Where it is missing, anybody can pose as another person.

## 2. Set up the EEG Framework

Enter this in the file `.env` in the data folder (in a project folder: `backend/.env`):

```
EEG_PUBLIC_URL=https://eeg.university.edu
EEG_PROXY_ADDRESSES=127.0.0.1
EEG_SSO_HEADER=X-Remote-User
EEG_SSO_LABEL=Sign in with university account
```

| Setting | Meaning |
| --- | --- |
| `EEG_PUBLIC_URL` | the address at which browsers open the EEG Framework |
| `EEG_PROXY_ADDRESSES` | addresses of the web server. The header only counts from there, and without this line the university sign-in is off. Separate several with commas |
| `EEG_SSO_HEADER` | name of the header with the identifier. Without this line the university sign-in is off |
| `EEG_SSO_LABEL` | label of the button on the sign-in page |
| `EEG_SSO_SECOND_FACTOR=1` | only set this if the university itself requires a second factor. The EEG Framework then does not ask again |

Then restart the EEG Framework.

## 3. Connect the accounts

Edit the account under *Administration → Accounts & roles*. At *Identifier of the university sign-in* enter what the web server supplies. If the field is empty, the user name counts. The lab creates accounts for new people as before. They do not need the start password for the university sign-in.

## 4. Check

1. Open `https://eeg.university.edu` and click the new button. After signing in at the university the start page appears.
2. Sign in with a university account that has no account in the EEG Framework. A message must appear, and you must not get in.
3. In the *Audit log* the sign-in shows the address of the browser, not that of the web server.

## Security

- Only the web server may be reachable from outside, not port 8000 or 8002.
- Only people responsible for the server may work on it. A program on the same computer can set the header itself.
- If subjects should open a questionnaire from outside but the team should not, create a second server name and forward it to port 8002. This port is only open when *Separate entrance for participants* is switched on and the EEG Framework is started in the lab network. Enter this name at `EEG_PUBLIC_URL`, because the invitations use it, and also the name for the team in `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,eeg.university.edu`. Otherwise the EEG Framework turns the team away.
- The rules of the roles still apply: *only from the lab network* blocks the university sign-in from home too.

This setup was checked with Apache 2.4.58 and a simple password sign-in in place of `mod_shib`. It has not been tried with a real identity provider yet.
