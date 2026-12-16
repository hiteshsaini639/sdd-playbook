#!/usr/bin/env python3
# Refuses a practice or a skill that grew past its length. The rule:
# practices/learning-loop.md → Written at once → Short, and pruned.
#
#   tests/practice-length.py           check, from the playbook's root
#   tests/practice-length.py --sizes   list every file's count, longest first
#
# A file's count is its words (as `wc -w` counts them) less its section
# "## Where these rules came from", the numbered stories its rules cite.
# A new file stays within LIMIT. A file already longer has a CEILING: its
# count when the check began, lowered as it shrinks and never raised. So a
# lesson added to a long file moves or trims something in the same commit.
import pathlib
import re
import sys

LIMIT = 1200
SLACK = 50                       # shrinking by more asks to lower the ceiling
STORIES = '## Where these rules came from'
CEILINGS = {                     # set 16 Dec 2026, when the check began
    'skills/sdd-feature/SKILL.md': 2074,
    'practices/ai-features.md': 1754,
    'practices/feature-loop.md': 1745,
    'practices/machines.md': 1640,
    'practices/verification-harness.md': 1462,
}

ROOT = pathlib.Path(__file__).resolve().parent.parent


def files():
    return sorted([*ROOT.glob('practices/*.md'), *ROOT.glob('skills/*/SKILL.md')])


def count(path):
    text, kept, skipping = path.read_text(), [], False
    for line in text.splitlines():
        if line.startswith('## '):
            skipping = line.strip() == STORIES
        if not skipping:
            kept.append(line)
    return len(re.findall(r'\S+', '\n'.join(kept)))


def problems():
    found, seen = [], set()
    for path in files():
        name = str(path.relative_to(ROOT))
        seen.add(name)
        n = count(path)
        cap = CEILINGS.get(name)
        if cap is None and n > LIMIT:
            found.append(f'{name}: {n} words, over the {LIMIT} a file may hold. '
                         f'Trim it, move each rule\'s story to its "{STORIES}" list, '
                         f'or split it by the moment each part is read.')
        elif cap is not None and n > cap:
            found.append(f'{name}: {n} words, over its ceiling of {cap}. A long file '
                         f'only shrinks: make room for what was added by trimming, '
                         f'moving a story to its "{STORIES}" list, or splitting it.')
        elif cap is not None and n <= LIMIT:
            found.append(f'{name}: {n} words, within {LIMIT}: take it off CEILINGS '
                         f'in tests/practice-length.py.')
        elif cap is not None and n < cap - SLACK:
            found.append(f'{name}: {n} words, well under its ceiling of {cap}: lower '
                         f'its ceiling in tests/practice-length.py to {n}.')
    for name in sorted(set(CEILINGS) - seen):
        found.append(f'{name}: on CEILINGS but gone: take it off.')
    return found


if __name__ == '__main__':
    if sys.argv[1:] == ['--sizes']:
        for n, path in sorted(((count(p), p) for p in files()), reverse=True):
            print(f'{n:6} {path.relative_to(ROOT)}')
        sys.exit(0)
    found = problems()
    for line in found:
        print(line)
    sys.exit(1 if found else 0)
