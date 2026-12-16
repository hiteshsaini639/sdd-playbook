#!/usr/bin/env python3
# Refuses a private word in the public playbook: a client project's name, a
# hostname, an ssh alias. The rule: practices/learning-loop.md → Written at
# once → With its origin.
#
#   tests/private-words.py              every tracked file, from the playbook's root
#   tests/private-words.py <msg-file>   a commit message, as git's commit-msg hook
#                                       (hooks/link.sh links it in playbook/)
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
FIX = ('The playbook is public: name a client\'s project by a neutral label '
       '("the health app"), and no host, address or person.')


def pattern():
    if not LIST.is_file():
        return None
    words = [w.strip() for w in LIST.read_text().splitlines()
             if w.strip() and not w.lstrip().startswith('#')]
    if not words:
        return None
    return re.compile('|'.join(rf'(?<![\w-]){re.escape(w)}(?![\w-])' for w in words),
                      re.IGNORECASE)


def check_message(found_in, path):
    lines = pathlib.Path(path).read_text().splitlines()
    hits = [m.group(0) for line in lines if not line.startswith('#')
            for m in [found_in.search(line)] if m]
    for word in dict.fromkeys(hits):
        print(f'commit message: "{word}" is on this machine\'s private list ({LIST}). {FIX}')
    return 1 if hits else 0


def check_files(found_in):
    tracked = subprocess.run(['git', '-C', str(ROOT), 'ls-files'],
                             capture_output=True, text=True).stdout.splitlines()
    found = 0
    for name in tracked:
        try:
            lines = (ROOT / name).read_text().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for n, line in enumerate(lines, 1):
            m = found_in.search(line)
            if m:
                found += 1
                print(f'{name}:{n}: "{m.group(0)}" is on this machine\'s private list ({LIST}). {FIX}')
    return 1 if found else 0


if __name__ == '__main__':
    found_in = pattern()
    if found_in is None:
        sys.exit(0)
    sys.exit(check_message(found_in, sys.argv[1]) if sys.argv[1:] else check_files(found_in))
