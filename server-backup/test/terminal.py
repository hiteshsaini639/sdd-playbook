"""terminal.py <command>...: runs it in a terminal of its own, types what its questions want,
and prints all that the terminal showed. /tmp/work/typed holds a line for each question: a part
of its words, a "|", the answer. A question is what ends in ": "."""
import os
import pty
import re
import select
import sys
import time

with open('/tmp/work/typed') as f:
    typed = [line.rstrip('\n').split('|') for line in f]
child, terminal = pty.fork()
if child == 0:
    os.execvp(sys.argv[1], sys.argv[1:])
shown, answered, end = '', 0, time.time() + 20
while True:
    if not select.select([terminal], [], [], max(0, end - time.time()))[0]:
        print('it waits for ever')
        os.kill(child, 9)
        break
    try:
        shown += os.read(terminal, 65536).decode()
    except OSError:  # it ended
        break
    question = re.search(r'[^\n]*: $', shown[answered:])
    answer = question and next((words for part, words in typed if part in question[0]), None)
    if answer is not None:
        answered = len(shown)
        os.write(terminal, f'{answer}\n'.encode())
print(shown.replace('\r\n', '\n'))
sys.exit(os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]))
