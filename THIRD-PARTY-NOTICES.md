# Third-party notices

The EEG Framework is licensed under the GNU Affero General Public License v3.0 or later (see `LICENSE`). It uses the
free software listed below. Each component keeps its own license. The full license texts come with the Python packages
(`site-packages/*.dist-info`), those of the web app are in `frontend/dist/licenses.md`, which every build writes. All of them are
compatible with the AGPL.

The versions are those pinned in `backend/requirements.txt`, `engine/requirements.txt` and `frontend/package-lock.json`.

## Backend (Python)

| Package | Version | License |
|---|---|---|
| Django | 6.0.11 | BSD-3-Clause |
| asgiref | 3.14.0 | BSD-3-Clause |
| sqlparse | 0.6.1 | BSD-3-Clause |
| tzdata | 2026.6 | Apache-2.0 |
| djangorestframework | 3.18.3 | BSD-3-Clause |
| django-cors-headers | 4.9.0 | MIT |
| numpy | 2.5.4 | BSD-3-Clause (the Windows wheel bundles OpenBLAS and other libraries under BSD-style licenses) |
| waitress | 3.0.2 | ZPL-2.1 |
| psycopg | 3.3.10 | LGPL-3.0-only |
| psycopg-binary | 3.3.10 | LGPL-3.0-only (the wheel bundles libpq, PostgreSQL License, and OpenSSL, Apache-2.0) |

## Engine (Python)

| Package | Version | License |
|---|---|---|
| fastapi | 0.141.1 | MIT |
| starlette | 1.11.2 | BSD-3-Clause |
| pydantic | 2.12.5 | MIT |
| pydantic_core | 2.41.5 | MIT |
| annotated-doc | 0.0.4 | MIT |
| annotated-types | 0.7.0 | MIT |
| typing-inspection | 0.4.2 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| anyio | 4.16.0 | MIT |
| idna | 3.22 | BSD-3-Clause |
| uvicorn | 0.41.0 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| click | 8.3.1 | BSD-3-Clause |
| colorama | 0.4.6 | BSD-3-Clause |
| httptools | 0.7.1 | MIT |
| watchfiles | 1.1.1 | MIT |
| websockets | 16.0 | BSD-3-Clause |
| pylsl | 1.18.6 | MIT (contains liblsl, MIT) |
| numpy | 2.5.4 | BSD-3-Clause |
| bleak (optional, installed by hand) | - | MIT |

## Web app (JavaScript)

Direct dependencies: `@fontsource-variable/inter`, `@vueup/vue-quill`, `axios`, `chart.js`, `dompurify`, `vue`, `vue-chartjs`, `vue-i18n`, `vue-router`. The table lists every package npm installs for
them (`npm install --omit=dev`); only the parts the app uses end up in the built web app (`frontend/dist`). Tools
that are only needed to develop and test (Vite, Vitest, ESLint, Playwright and their dependencies) are not
part of the program and are not listed.

| Package | Version | License |
|---|---|---|
| @babel/generator | 7.29.14 | MIT |
| @babel/helper-string-parser | 7.29.14 | MIT |
| @babel/helper-validator-identifier | 7.29.7 | MIT |
| @babel/parser | 7.29.14 | MIT |
| @babel/types | 7.29.14 | MIT |
| @fontsource-variable/inter | 5.3.0 | OFL-1.1 |
| @intlify/core-base | 11.6.0 | MIT |
| @intlify/devtools-types | 11.6.0 | MIT |
| @intlify/message-compiler | 11.6.0 | MIT |
| @intlify/shared | 11.6.0 | MIT |
| @jridgewell/gen-mapping | 0.3.13 | MIT |
| @jridgewell/remapping | 2.3.5 | MIT |
| @jridgewell/resolve-uri | 3.1.2 | MIT |
| @jridgewell/sourcemap-codec | 1.6.0 | MIT |
| @jridgewell/trace-mapping | 0.3.31 | MIT |
| @kurkle/color | 0.3.4 | MIT |
| @types/trusted-types | 2.0.7 | MIT |
| @vue-macros/common | 3.1.2 | MIT |
| @vue/compiler-core | 3.5.45 | MIT |
| @vue/compiler-dom | 3.5.45 | MIT |
| @vue/compiler-sfc | 3.5.45 | MIT |
| @vue/compiler-ssr | 3.5.45 | MIT |
| @vue/reactivity | 3.5.45 | MIT |
| @vue/runtime-core | 3.5.45 | MIT |
| @vue/runtime-dom | 3.5.45 | MIT |
| @vue/server-renderer | 3.5.45 | MIT |
| @vue/shared | 3.5.45 | MIT |
| @vueup/vue-quill | 1.5.5 | MIT |
| acorn | 8.16.0 | MIT |
| agent-base | 6.0.2 | MIT |
| ast-kit | 2.2.0 | MIT |
| ast-walker-scope | 0.8.3 | MIT |
| asynckit | 0.4.0 | MIT |
| axios | 1.23.0 | MIT |
| birpc | 2.9.0 | MIT |
| call-bind-apply-helpers | 1.0.2 | MIT |
| chart.js | 4.5.1 | MIT |
| chokidar | 5.0.0 | MIT |
| combined-stream | 1.0.8 | MIT |
| confbox | 0.2.4 | MIT |
| csstype | 3.2.3 | MIT |
| debug | 4.4.3 | MIT |
| delayed-stream | 1.0.0 | MIT |
| dompurify | 3.5.2 | (MPL-2.0 OR Apache-2.0) |
| dunder-proto | 1.0.1 | MIT |
| entities | 7.0.1 | BSD-2-Clause |
| es-define-property | 1.0.1 | MIT |
| es-errors | 1.3.0 | MIT |
| es-object-atoms | 1.1.2 | MIT |
| es-set-tostringtag | 2.1.0 | MIT |
| estree-walker | 2.0.2 | MIT |
| eventemitter3 | 5.0.4 | MIT |
| exsolve | 1.0.8 | MIT |
| fast-diff | 1.3.0 | Apache-2.0 |
| fdir | 6.5.0 | MIT |
| follow-redirects | 1.16.3 | MIT |
| form-data | 4.0.6 | MIT |
| function-bind | 1.1.2 | MIT |
| get-intrinsic | 1.3.0 | MIT |
| get-proto | 1.0.1 | MIT |
| gopd | 1.2.0 | MIT |
| has-symbols | 1.1.0 | MIT |
| has-tostringtag | 1.0.2 | MIT |
| hasown | 2.0.4 | MIT |
| hookable | 5.5.3 | MIT |
| https-proxy-agent | 5.0.1 | MIT |
| jsesc | 3.1.0 | MIT |
| json5 | 2.2.3 | MIT |
| local-pkg | 1.1.2 | MIT |
| lodash-es | 4.18.1 | MIT |
| lodash.clonedeep | 4.5.0 | MIT |
| lodash.isequal | 4.5.0 | MIT |
| magic-string | 0.30.21 | MIT |
| magic-string-ast | 1.0.3 | MIT |
| math-intrinsics | 1.1.0 | MIT |
| mime-db | 1.52.0 | MIT |
| mime-types | 2.1.35 | MIT |
| mlly | 1.8.1 | MIT |
| mlly/confbox | 0.1.8 | MIT |
| mlly/pkg-types | 1.3.1 | MIT |
| ms | 2.1.3 | MIT |
| muggle-string | 0.4.1 | MIT |
| nanoid | 3.3.20 | MIT |
| parchment | 3.0.0 | BSD-3-Clause |
| pathe | 2.0.3 | MIT |
| picocolors | 1.1.1 | ISC |
| picomatch | 4.0.7 | MIT |
| pkg-types | 2.3.0 | MIT |
| postcss | 8.5.33 | MIT |
| quansync | 0.2.11 | MIT |
| quill | 2.0.2 | BSD-3-Clause |
| quill-delta | 5.1.0 | MIT |
| readdirp | 5.0.0 | MIT |
| scule | 1.3.0 | MIT |
| source-map-js | 1.2.2 | BSD-3-Clause |
| tinyglobby | 0.2.15 | MIT |
| ufo | 1.6.3 | MIT |
| unplugin | 3.0.0 | MIT |
| unplugin-utils | 0.3.1 | MIT |
| vue | 3.5.45 | MIT |
| vue-chartjs | 5.3.3 | MIT |
| vue-i18n | 11.6.0 | MIT |
| vue-i18n/@vue/devtools-api | 6.6.4 | MIT |
| vue-router | 5.0.3 | MIT |
| vue-router/@vue/devtools-api | 8.0.7 | MIT |
| vue-router/@vue/devtools-kit | 8.0.7 | MIT |
| vue-router/@vue/devtools-shared | 8.0.7 | MIT |
| vue-router/perfect-debounce | 2.1.0 | MIT |
| webpack-virtual-modules | 0.6.2 | MIT |
| yaml | 2.9.1 | ISC |

## Optional Python package for add-ons (downloaded only on request)

Not part of the program or the setup files. *Python for add-ons* fetches it on a click, or it comes from a file. Every wheel
contains the license texts of its library. The complete list with addresses and checksums is
`backend/eeg_api/resources/python_pack.json`.

| Component | Version | License |
|---|---|---|
| Pyodide (CPython 3.14.2 for the browser) | 314.0.8 | MPL-2.0 (CPython: PSF-2.0) |
| NumPy | 2.4.6 | BSD-3-Clause and others of the same kind |
| SciPy | 1.18.0 | BSD-3-Clause |
| pandas | 3.0.2 | BSD-3-Clause |
| Matplotlib | 3.10.8 | PSF-based (Matplotlib license) |
| scikit-learn | 1.8.0 | BSD-3-Clause |
| statsmodels | 0.14.6 | BSD-3-Clause |
| PyWavelets | 1.9.0 | MIT |
| MNE-Python | 1.13.2 | BSD-3-Clause |
| NeuroKit2 | 0.3.0 | MIT |

Further small libraries these need (among others Pillow, fontTools, Jinja2, requests, certifi: MPL-2.0) come under MIT, BSD, Apache-2.0,
PSF or MPL-2.0 licenses.

## Part of the installed program (setup files)

| Component | License | Note |
|---|---|---|
| Python (CPython runtime) | PSF-2.0 | the program brings its own copy of Python; the runtime contains further components (OpenSSL: Apache-2.0, libffi: MIT, SQLite: public domain, zlib: zlib license, among others) whose notices are in `python/LICENSE.txt` of the installed program |
| LabRecorder 1.18.0 | MIT | optional, for LSL recordings (https://github.com/labstreaminglayer/App-LabRecorder) |
| Inno Setup | Inno Setup License | builds the setup files; the setup and uninstall program it puts into them is covered by its license (https://jrsoftware.org/files/is/license.txt) |
| Inter (font) | OFL-1.1 | via `@fontsource-variable/inter` |

## Icons

The icons of the app (`frontend/src/utils/ui/icons.js`) and the desktop icons (`tools/symbole`) were made for this
project and fall under its license.
