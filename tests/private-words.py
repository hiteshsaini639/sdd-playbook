#!/usr/bin/env python3
# Refuses a private word in the public playbook: a client project's name, a
# hostname, an ssh alias. The rule: practices/learning-loop.md → Written at
# once → With its origin.
#
# The words are in ~/.config/sdd-playbook/private-words (SDD_PRIVATE_WORDS
# overrides the path), one a line, # for a note: on the machine and in no
# repo, since a list here would publish them. Without that file (CI, a
# stranger's clone) it checks nothing.
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIST = pathlib.Path(os.environ.get('SDD_PRIVATE_WORDS')
                    or pathlib.Path.home() / '.config/sdd-playbook/private-words')


def main():
    if not LIST.is_file():
        return 0
    words = [w.strip() for w in LIST.read_text().splitlines()
             if w.strip() and not w.lstrip().startswith('#')]
    if not words:
        return 0
    pattern = re.compile('|'.join(rf'(?<![\w-]){re.escape(w)}(?![\w-])' for w in words),
                         re.IGNORECASE)
    tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-files'],
                             capture_output=True, text=True).stdout.splitlines()
    found = 0
    for name in tracked:
        try:
            lines = (ROOT / name).read_text().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            m = pattern.search(line)
            if m:
                found += 1
                print(f'{name}:{n}: "{m.group(0)}" is on this machine\'s private list '
                      f'({LIST}). The playbook is public: name a client\'s project by a '
                      f'neutral label ("the health app"), and no host, address or person.')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
