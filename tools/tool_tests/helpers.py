import os
import socket
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get('EEG_CHECK_ROOT') or Path(__file__).resolve().parents[2]).resolve()
sys.path.insert(0, str(ROOT / 'tools'))

import project_setup          # noqa: E402


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def wait_until(condition, seconds=20):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return False


def make_files(root, names, text='x'):
    for name in names:
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')


class FakeSetup(project_setup.Setup):

    def __init__(self, root, node='v22.14.0', programs=('node', 'winget'), fail=(), answer=False, older_database=False,
                 **options):
        self.said, self.older_database = [], older_database
        super().__init__(root=root, out=self.said.append, ask=lambda question: answer, windows=True,
                         python='python', **options)
        for folder in (self.backend, self.engine, self.frontend):
            folder.mkdir(parents=True, exist_ok=True)
        (self.backend / 'requirements.txt').write_text('Django==6.0.3\n')
        (self.engine / 'requirements.txt').write_text('fastapi==0.135.1\n')
        (self.frontend / 'package.json').write_text('{}')
        self.node, self.programs, self.fail = node, set(programs), fail
        self.commands, self.importable, self.migrated, self.browser, self.links, self.link_envs = [], set(), False, False, {}, []

    def run(self, command, cwd, env=None):
        text = ' '.join(str(part) for part in command)
        self.commands.append(text)
        if any(word in text for word in self.fail):
            return False
        folder = Path(cwd)
        if '-m venv' in text:
            python = self.venv_python(folder)
            python.parent.mkdir(parents=True)
            python.write_text('')
        elif 'pip install' in text:
            self.importable.add(folder.name)
        elif 'migrate --no-input' in text:
            self.migrated = True
        elif 'npm install' in text:
            (folder / 'node_modules' / 'vite').mkdir(parents=True, exist_ok=True)
        elif 'playwright install' in text:
            self.browser = True
        elif 'powershell' in text and 'EEG_LNK_TARGET' in env:
            self.link_envs.append(env)
            self.links[env['EEG_LNK_NAME']] = (env['EEG_LNK_TARGET'], env['EEG_LNK_ARGS'], env['EEG_LNK_ICON'] + ',0')
        elif 'powershell' in text:
            folder = env['EEG_LNK_FOLDER'].lower()
            for name in env['EEG_LNK_NAMES'].split('|'):
                if name in self.links and folder in ' '.join(self.links[name]).lower():
                    del self.links[name]
        elif 'winget' in text:
            self.programs.add('node-after-restart')
        return True

    def probe(self, command, cwd=None):
        text = ' '.join(str(part) for part in command)
        if 'migrate --check' in text:
            return self.migrated
        return Path(cwd or command[0]).name in self.importable or any(name in text for name in self.importable)

    def capture(self, command, env=None):
        if command[:2] == ['node', '--version']:
            return self.node
        if 'showmigrations' in command:
            return 'eeg_api\n [X] 0001_initial\n [ ] 0038_guides_right' if self.older_database else 'eeg_api\n [ ] 0001_initial'
        return '\n'.join('|'.join((name, *link)) for name, link in self.links.items())

    def chromium(self):
        return self.browser

    def which(self, name):
        return name if name in self.programs else None
