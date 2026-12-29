#!/usr/bin/python3 -I
"""Sets the store outside up, once, and proves it. The owner runs this in a terminal of their
own, on their own computer, after install.sh has put the job on the server:

    server-backup/setup.py

It asks for the store's master key, uses it here and keeps it nowhere. It shows nothing
secret, and puts nothing secret on a command line. A run that stopped half way is started
again: it uses the opening key and the bucket that are there. The file "settings" on the
server is written last, and says that the set-up is complete."""
import base64
import getpass
import http.client
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

LOCK = 30  # days in which nobody can change or delete a copy
# The store's rule deletes nothing that is locked, so it starts a day after the lock ends.
HIDE, DELETE = 31, 1  # days from storing to hiding, and from hiding to deleting

API = os.environ.get('SERVER_BACKUP_STORE_API', 'https://api.backblazeb2.com')
WATCHER = r'https://hc-ping\.com/[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}'
KEY_FILE = os.path.expanduser('~/server-backup-key.txt')
CONF = '/etc/server-backup'
STORE = '/usr/local/sbin/server-backup-store'
# The calls that take the account's ID. The store refuses a field that a call does not take.
OF_ACCOUNT = ('b2_list_buckets', 'b2_create_bucket', 'b2_update_bucket', 'b2_create_key')

PLAN = f"""
On your word, this will:
  1. make the key that opens the copies, in {KEY_FILE},
     or use the one that is there
  2. make a private bucket in your store. What is put in it is locked for {LOCK} days, which
     nobody can lift, you included, and is then removed by itself
  3. make the server's own key, which adds files to that bucket and does nothing else
  4. put that key, the watcher's two addresses and the public half of the first key on the
     server, in {CONF}, for root alone
  5. store a small test file, and try everything that must be refused
Your master key is used for this and kept nowhere.
"""

SETTINGS = """# The nightly backups' settings. Nothing in this file is secret.
# The public half of the owner's key: it closes a copy, and cannot open one.
RECIPIENT="{recipient}"
# Names of databases not to copy, with a space between them.
LEAVE_OUT=""
"""

LAST_WORDS = f"""
Done: the store is set up, and does what it should.

One thing is left, and only you can do it: keep the key that opens the copies. Without it
nobody can ever read them, not you and not the store.
  1. Open {KEY_FILE}
  2. Save its line that starts with AGE-SECRET-KEY in your password manager.
  3. Write or print the same line on paper, and keep it away from this computer.
Never put it on the server, in a repository or in a chat. Keep the file until the first
practice has opened a copy with it. Then delete the file.
"""


class Refused(Exception):
    """What the store answered: its number and its own code, never its words, which could repeat a key."""


class Account:
    """The store, as one key sees it."""

    def __init__(self, key_id, key):
        basic = base64.b64encode(f'{key_id}:{key}'.encode()).decode()
        account = json.loads(ask(f'{API}/b2api/v4/b2_authorize_account', f'Basic {basic}'))
        self.id, self.token = account['accountId'], account['authorizationToken']
        self.at = account['apiInfo']['storageApi']

    def ask(self, name, **fields):
        base = self.at['downloadUrl' if name == 'b2_download_file_by_id' else 'apiUrl']
        try:
            return ask(f'{base}/b2api/v4/{name}', self.token, fields)
        except Refused as answer:
            raise Refused(f'{answer}, to {name}') from None

    def call(self, name, **fields):
        if name in OF_ACCOUNT:
            fields['accountId'] = self.id
        return json.loads(self.ask(name, **fields))

    def refuses(self, name, **fields):
        """This key has no right to that call. A lock that refuses says access_denied, and says nothing of the key."""
        try:
            self.ask(name, **fields)
        except Refused as answer:
            if not str(answer).startswith('401'):
                raise
            return str(answer).startswith('401 unauthorized')
        return False


def ask(url, authorization, fields=None):
    body = None if fields is None else json.dumps(fields).encode()
    request = urllib.request.Request(url, data=body, headers={'Authorization': authorization, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.read()
    except urllib.error.HTTPError as error:
        try:
            code = json.load(error)['code']
        except Exception:
            code = ''
        raise Refused(f'{error.code} {code}' if re.fullmatch('[a-z_]{1,40}', str(code)) else str(error.code)) from None
    except (OSError, http.client.HTTPException) as error:
        raise Refused(type(error).__name__) from None


def on_server(server, command, content='', **more):
    return subprocess.run(['ssh', server, command], input=content, text=True, **more)


def look_at(server):
    said = on_server(server, f"""
        if [ "$(id -u)" != 0 ]; then echo 'its user there is not root'
        elif [ -e {CONF}/settings ]; then echo 'its backups are set up already'
        elif [ ! -d {CONF} ] || [ ! -x {STORE} ]; then echo 'the job is not installed there (install.sh)'
        else echo ready; fi""", stdout=subprocess.PIPE).stdout.strip().split('\n')[-1]
    if said != 'ready':
        sys.exit(f"Nothing was changed: {said or 'the server could not be reached'}.")


def put(server, name, content):
    """The whole file or none of it: half of "settings", from a line that broke, would count as a finished set-up."""
    done = on_server(server, f'''umask 077; cd {CONF} && cat > .{name} &&
        [ "$(stat -c %s .{name})" = {len(content)} ] && mv .{name} {name}''', content)
    if done.returncode:
        sys.exit(f'Stopped: {name} could not be written on the server. Start this again.')


def ask_watcher(what):
    address = getpass.getpass(f"The watcher's address for the {what} (not shown): ").strip()
    if not re.fullmatch(WATCHER, address):
        sys.exit("Nothing was changed: that is not a check's address, which is https://hc-ping.com/ and a long code.")
    return address


def opening_key():
    """Makes the key that opens the copies, unless there is one, and gives its public half."""
    if not os.path.exists(KEY_FILE):
        subprocess.run(['age-keygen', '-o', KEY_FILE], check=True, capture_output=True)  # readable by its owner alone
    public = subprocess.run(['age-keygen', '-y', KEY_FILE], capture_output=True, text=True).stdout.strip()
    if not re.fullmatch('age1[0-9a-z]{58}', public):
        sys.exit(f'Nothing was changed: {KEY_FILE} is there, and holds no opening key. Move it away and start this again.')
    return public


def make_bucket(master):
    # A run that stopped half way left its bucket marked, and that one is used.
    left = [b for b in master.call('b2_list_buckets')['buckets'] if b['bucketInfo'].get('server-backup') == 'unfinished']
    bucket = left[0] if left else master.call(
        'b2_create_bucket', bucketName=f'server-backups-{secrets.token_hex(4)}', bucketType='allPrivate',
        bucketInfo={'server-backup': 'unfinished'}, fileLockEnabled=True)
    master.call('b2_update_bucket', bucketId=bucket['bucketId'], bucketType='allPrivate',
                defaultRetention={'mode': 'compliance', 'period': {'duration': LOCK, 'unit': 'days'}},
                lifecycleRules=[{'fileNamePrefix': '', 'daysFromUploadingToHiding': HIDE, 'daysFromHidingToDeleting': DELETE}])
    print(f"\nThe bucket is {bucket['bucketName']}, in the region {master.at['s3ApiUrl'].split('.')[1]}.")
    return bucket['bucketId']


def prove(server, master, added, bucket):
    """Tries it all with a small file, says what it finds, and ends the run if one thing is not as it should be."""
    wrong = []

    def found(good, words, otherwise=''):
        print(f"  {'yes' if good else 'NO '}  {words}{f': {otherwise}' if otherwise and not good else ''}")
        if not good:
            wrong.append(words)

    print('The server stores a small test file with its new key:')
    name = f"setup-test/{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.txt"
    # Through cat, since what ssh gives a command as its input cannot always be opened as a file.
    if on_server(server, f'cat | {STORE} /dev/stdin {name}', 'A test file of the set-up. The store removes it by itself.\n').returncode:
        sys.exit('Stopped: the server could not store it. Start this again.')

    print('\nWhat your master key sees of it:')
    file = master.call('b2_list_file_versions', bucketId=bucket, prefix=name)['files'][0]
    lock = file['fileRetention']['value']
    days = ((lock['retainUntilTimestamp'] or 0) - file['uploadTimestamp']) / 86_400_000
    found(lock['mode'] == 'compliance' and abs(days - LOCK) < 0.01, f'locked for {LOCK} days, and nobody can lift that',
          f"it says {lock['mode']}, {days:.1f} days" if lock['mode'] else 'it has no lock')
    now = master.call('b2_list_buckets', bucketId=bucket)['buckets'][0]
    rules = [(r['fileNamePrefix'], r['daysFromUploadingToHiding'], r['daysFromHidingToDeleting']) for r in now['lifecycleRules']]
    found(rules == [('', HIDE, DELETE)], f'removed by itself: hidden after {HIDE} days, deleted {DELETE} day later')
    found(now['bucketType'] == 'allPrivate', 'the bucket is private')

    print("\nWhat the server's key may do:")
    own = Account(added['applicationKeyId'], added['applicationKey'])
    allowed = own.at['allowed']
    found(allowed['capabilities'] == ['writeFiles'] and [b['id'] for b in allowed['buckets'] or []] == [bucket],
          "the server's key adds files to this bucket, and has no other right")
    found(own.refuses('b2_download_file_by_id', fileId=file['fileId']), "the server's key is refused reading")
    found(own.refuses('b2_list_file_versions', bucketId=bucket), "the server's key is refused listing")
    found(own.refuses('b2_delete_file_version', fileId=file['fileId'], fileName=name), "the server's key is refused deleting")
    if wrong:
        sys.exit('\nNOT SET UP: each line above with a NO is not as it should be. No copy will be stored until it is.')


def main():
    if not sys.stdin.isatty():
        sys.exit('Run this in a terminal of your own: it asks for secrets.')
    for tool, package in (('ssh', 'openssh-client'), ('age-keygen', 'age')):
        if not shutil.which(tool):
            sys.exit(f'{tool} is not on this computer: apt-get install {package}')
    server = input("The server's name for ssh: ").strip()
    if not re.fullmatch(r'\w[\w.@-]*', server):
        sys.exit('Nothing was changed: that is not a name for ssh.')
    look_at(server)
    print(PLAN)
    key_id = input("The store's master key, its ID: ").strip()
    key = getpass.getpass('The master key itself (not shown): ').strip()
    night, practice = ask_watcher('night'), ask_watcher('practice')
    if night == practice:
        sys.exit('Nothing was changed: the two addresses are the same one.')
    if input('Go on? Type yes: ').strip().lower() != 'yes':
        sys.exit('Nothing was changed.')

    try:
        master = Account(key_id, key)
    except Refused as answer:
        sys.exit(f'Nothing was changed: the store did not take that key ({answer}).')
    recipient = opening_key()
    bucket = make_bucket(master)
    # That right also hides a file from a list of names. The copy itself stays, locked, and a list of versions has it.
    added = master.call('b2_create_key', keyName='server-backup-add-only', capabilities=['writeFiles'], bucketIds=[bucket])
    try:
        put(server, 'store.json', json.dumps({
            'api': API, 'keyId': added['applicationKeyId'], 'key': added['applicationKey'], 'bucketId': bucket}) + '\n')
        put(server, 'ping-night', night + '\n')
        put(server, 'ping-practice', practice + '\n')
        prove(server, master, added, bucket)
        master.call('b2_update_bucket', bucketId=bucket, bucketInfo={})
    except BaseException:
        # A key that nothing will use, or that can do too much.
        try:
            master.call('b2_delete_key', applicationKeyId=added['applicationKeyId'])
        except (Refused, ValueError):
            print("The key made for the server is still there: delete server-backup-add-only on the store's website.")
        raise
    put(server, 'settings', SETTINGS.format(recipient=recipient))
    print(LAST_WORDS)


try:
    main()
except (Refused, ValueError, LookupError) as answer:  # the last two: it is not the store that answered
    sys.exit(f'Stopped: the store did not do what was asked ({answer}). Start this again.')
except (KeyboardInterrupt, EOFError):
    sys.exit('\nStopped by you. Start this again: until it ends with "Done", nothing is set up.')
