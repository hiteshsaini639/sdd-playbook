"""Stands in for the outside store (Backblaze B2's calls) and for the watcher, on
127.0.0.1:8090. A key does only what it holds, an upload answers with what arrived, and a
bucket locks and refuses as Backblaze's own pages of each call say. The watcher answers 200 to
every signal and says in the body whether it knows the address.

In /tmp/work: "requests" holds all it was sent, a line of JSON each, and "store" the files it
keeps. "answers" makes the store misbehave, a line for each try, used up in order; one that
starts with "always " stays. "watcher" set to "silent" leaves a signal without an answer, and
a file named "slow" makes every answer late. "wrong" makes the store set up other than it was
asked, in one way. /state tells what the store holds."""
import base64
import hashlib
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

BASE = 'http://127.0.0.1:8090'
WORK = '/tmp/work'
DAY = 86_400_000  # the store counts in milliseconds
EVERY_RIGHT = ['listKeys', 'writeKeys', 'deleteKeys', 'listBuckets', 'writeBuckets', 'readBucketRetentions',
               'writeBucketRetentions', 'listFiles', 'readFiles', 'readFileRetentions', 'writeFiles', 'deleteFiles']
KEYS = {
    'server': {'secret': 'server-secret-key', 'may': ['writeFiles'], 'buckets': ['b1']},
    'master': {'secret': 'master-secret-key', 'may': EVERY_RIGHT, 'buckets': None},
}
BUCKETS = {'b1': {'bucketId': 'b1', 'bucketName': 'for-the-job', 'bucketType': 'allPrivate', 'bucketInfo': {},
                  'lifecycleRules': [], 'fileLockEnabled': False, 'defaultRetention': None}}
FILES = {}
CHECKS = {f'/ping/{check}-code{end}' for check in ('night', 'practice') for end in ('', '/fail')}
# The fields each call takes, from the store's own page of it. Any other is refused, as the real
# store does: the account's ID, too, by a call that does not list it.
FIELDS = {
    'b2_list_buckets': {'accountId', 'bucketId', 'bucketName', 'bucketTypes'},
    'b2_create_bucket': {'accountId', 'bucketName', 'bucketType', 'bucketInfo', 'fileLockEnabled', 'lifecycleRules'},
    'b2_update_bucket': {'accountId', 'bucketId', 'bucketType', 'bucketInfo', 'fileLockEnabled', 'lifecycleRules', 'defaultRetention'},
    'b2_create_key': {'accountId', 'capabilities', 'keyName', 'validDurationInSeconds', 'bucketIds', 'namePrefix'},
    'b2_delete_key': {'applicationKeyId'},
    'b2_get_upload_url': {'bucketId'},
    'b2_list_file_versions': {'bucketId', 'startFileName', 'startFileId', 'maxFileCount', 'prefix', 'delimiter'},
    'b2_download_file_by_id': {'fileId'},
    'b2_delete_file_version': {'fileName', 'fileId', 'bypassGovernance'},
}


def read(name):
    try:
        with open(f'{WORK}/{name}') as f:
            return f.read()
    except FileNotFoundError:
        return ''


def wrong(what):
    return read('wrong').strip() == what


def next_answer():
    first, _, rest = read('answers').partition('\n')
    if first.startswith('always '):
        return first.removeprefix('always ')
    if first:
        with open(f'{WORK}/answers', 'w') as f:
            f.write(rest)
    return first


class StandIn(BaseHTTPRequestHandler):
    trouble = ''  # what goes wrong in the try under way: each starts by signing in

    def log_message(self, *_):
        pass

    def say(self, status, body):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def may(self, capability, bucket=None):
        key = KEYS.get(self.headers.get('Authorization', '').removeprefix('token-'))
        if key and capability in key['may'] and (key['buckets'] is None or bucket in key['buckets']):
            return True
        self.say(401, {'code': 'unauthorized' if key else 'bad_auth_token'})
        return False

    def asked(self, url, body):
        """A call's fields, from its address or its body: the store takes either. None once refused."""
        fields = json.loads(body) if body else {name: value[0] for name, value in parse_qs(url.query).items()}
        known = FIELDS[url.path.rsplit('/', 1)[-1]]
        if not set(fields) <= known or ('accountId' in known and fields.get('accountId') != 'acc'):
            return self.say(400, {'code': 'bad_request'})
        return fields

    def any(self):
        url = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        signal = url.path.startswith('/ping/')
        with open(f'{WORK}/requests', 'a') as f:
            shown = body.decode('latin1') if signal else len(body)
            f.write(json.dumps({'at': time.time(), 'path': self.path, 'headers': dict(self.headers), 'body': shown}) + '\n')
        if os.path.exists(f'{WORK}/slow'):
            time.sleep(0.15)
        if url.path == '/state':
            shown = [{**file, 'body': len(file['body'])} for file in FILES.values()]
            return self.say(200, {'keys': KEYS, 'buckets': BUCKETS, 'files': shown})
        if signal:
            return time.sleep(3) if read('watcher').strip() == 'silent' else self.say(200, b'OK' if url.path in CHECKS else b'OK (not found)')
        call = getattr(self, url.path.rsplit('/', 1)[-1], None) if '/b2_' in url.path else None
        return call(url, body) if call else self.say(404, {'code': 'not_found'})

    do_GET = do_POST = any

    def b2_authorize_account(self, url, body):
        StandIn.trouble = next_answer()
        if self.trouble == 'hangup':
            return None
        user, _, secret = base64.b64decode(self.headers['Authorization'].removeprefix('Basic ')).decode().partition(':')
        key = KEYS.get(user)
        if not key or key['secret'] != secret:
            return self.say(401, {'code': 'unauthorized'})
        allowed = {'capabilities': key.get('says', key['may']), 'namePrefix': None,
                   'buckets': key['buckets'] and [{'id': b, 'name': BUCKETS[b]['bucketName']} for b in key['buckets']]}
        return self.say(200, {'accountId': 'acc', 'authorizationToken': f'token-{user}', 'apiInfo': {'storageApi': {
            'apiUrl': BASE, 'downloadUrl': BASE, 's3ApiUrl': 'https://s3.stand-in.example', 'allowed': allowed}}})

    def b2_create_bucket(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('writeBuckets') or not self.may('writeBucketRetentions'):
            return None
        if not re.fullmatch(r'(?!b2-)[A-Za-z0-9-]{6,63}', asked['bucketName']):
            return self.say(400, {'code': 'bad_request'})
        if any(b['bucketName'] == asked['bucketName'] for b in BUCKETS.values()):
            return self.say(400, {'code': 'duplicate_bucket_name'})
        made = f'made{len(BUCKETS)}'
        BUCKETS[made] = {**BUCKETS['b1'], **asked, 'bucketId': made}
        return self.say(200, self.shown(BUCKETS[made]))

    def b2_update_bucket(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('writeBuckets') or not self.may('writeBucketRetentions'):
            return None
        bucket = BUCKETS.get(asked['bucketId'])
        if not bucket:
            return self.say(400, {'code': 'bad_bucket_id'})
        if asked.get('defaultRetention') and not bucket['fileLockEnabled']:
            return self.say(400, {'code': 'bad_request'})
        bucket.update(asked)
        return self.say(200, self.shown(bucket))

    def b2_list_buckets(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('listBuckets', asked.get('bucketId')):
            return None
        if wrong('garbage'):
            return self.say(200, b'<html>Sign in to the network</html>')
        return self.say(200, {'buckets': [self.shown(b) for b in BUCKETS.values() if asked.get('bucketId', b['bucketId']) == b['bucketId']]})

    def shown(self, bucket):
        rules = [{'daysFromStartingToCancelingUnfinishedLargeFiles': None, **rule} for rule in bucket['lifecycleRules']]
        if wrong('40 days'):
            rules = [{**rule, 'daysFromUploadingToHiding': 40} for rule in rules]
        return {**{field: bucket[field] for field in ('bucketId', 'bucketName', 'bucketInfo')}, 'lifecycleRules': rules,
                'bucketType': 'allPublic' if wrong('public') else bucket['bucketType'],
                'fileLockConfiguration': {'isClientAuthorizedToRead': True, 'value': {
                    'isFileLockEnabled': bucket['fileLockEnabled'],
                    'defaultRetention': bucket['defaultRetention'] or {'mode': None, 'period': None}}}}

    def b2_create_key(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('writeKeys'):
            return None
        if wrong('echo'):
            return self.say(400, {'code': 'made-secret-key', 'message': 'made-secret-key'})
        if not set(asked['capabilities']) <= set(EVERY_RIGHT) or not re.fullmatch('[A-Za-z0-9-]{1,100}', asked['keyName']):
            return self.say(400, {'code': 'bad_request'})
        if not set(asked.get('bucketIds') or []) <= set(BUCKETS):
            return self.say(400, {'code': 'bad_bucket_id'})
        made = f'made{time.time_ns()}'
        key = KEYS[made] = {'secret': f'{made}-secret-key', 'may': asked['capabilities'], 'buckets': asked.get('bucketIds')}
        kind, _, right = read('wrong').strip().partition(' ')
        if kind == 'holds':  # and does not say so
            key.update(says=key['may'], may=[*key['may'], right])
        if kind == 'says':
            key['says'] = [*key['may'], right]
        if wrong('any bucket'):
            key['buckets'] = None
        return self.say(200, {'accountId': 'acc', 'keyName': asked['keyName'], 'applicationKeyId': made,
                              'applicationKey': key['secret'], 'capabilities': asked['capabilities'], 'bucketIds': asked.get('bucketIds')})

    def b2_delete_key(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('deleteKeys'):
            return None
        if KEYS.pop(asked['applicationKeyId'], None) is None:
            return self.say(400, {'code': 'bad_request'})
        return self.say(200, {'applicationKeyId': asked['applicationKeyId']})

    def b2_get_upload_url(self, url, body):
        if self.trouble == 'garbage':
            return self.say(200, b'<html>Back soon</html>')
        asked = self.asked(url, body)
        bucket = asked and asked['bucketId']
        if not asked or not self.may('writeFiles', bucket):
            return None
        if bucket not in BUCKETS:
            return self.say(400, {'code': 'bad_bucket_id'})
        return self.say(200, {'uploadUrl': f'{BASE}/b2_upload_file?bucket={bucket}', 'authorizationToken': 'upload-token'})

    def b2_upload_file(self, url, body):
        if self.headers['Authorization'] != 'upload-token':
            return self.say(401, {'code': 'bad_auth_token'})
        if self.trouble.isdigit():
            return self.say(int(self.trouble), {'code': 'cap_exceeded'})
        if self.trouble == 'echo':  # an answer that repeats what must stay out of the log
            return self.say(400, {'code': f"{self.headers['Authorization']} server-secret-key", 'message': 'server-secret-key'})
        if self.trouble == 'wait':
            open(f'{WORK}/uploading', 'w').close()
            for _ in range(200):
                if os.path.exists(f'{WORK}/go'):
                    break
                time.sleep(0.05)
        if self.trouble == 'damage':
            body = body[:-1] + b'?'
        name = unquote(self.headers['X-Bz-File-Name'])
        path = f'{WORK}/store/{name}'
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(body)
        size = len(body) - (self.trouble == 'short')
        bucket = parse_qs(url.query)['bucket'][0]
        now = time.time_ns() // 1_000_000
        file = {'fileId': f'file{len(FILES)}', 'fileName': name, 'bucketId': bucket, 'action': 'upload', 'contentLength': size,
                'contentSha1': hashlib.sha1(body).hexdigest(), 'uploadTimestamp': now, 'mode': None, 'until': None, 'body': body}
        lock = BUCKETS[bucket]['defaultRetention']
        if lock:
            days = 29 if wrong('29 days') else lock['period']['duration']
            file.update(mode='governance' if wrong('governance') else lock['mode'], until=now + days * DAY)
        FILES[file['fileId']] = file
        # Its size is a number in a list of files, and text in the answer to an upload.
        return self.say(200, {**self.told(file), 'contentLength': str(size)})

    def told(self, file):
        key = KEYS.get(self.headers['Authorization'].removeprefix('token-'))
        may = bool(key) and 'readFileRetentions' in key['may']
        return {**{field: value for field, value in file.items() if field not in ('mode', 'until', 'body')}, 'fileRetention': {
            'isClientAuthorizedToRead': may, 'value': {'mode': file['mode'], 'retainUntilTimestamp': file['until']} if may else None}}

    def b2_list_file_versions(self, url, body):
        asked = self.asked(url, body)
        if not asked or not self.may('listFiles', asked['bucketId']):
            return None
        found = [f for f in FILES.values() if f['bucketId'] == asked['bucketId'] and f['fileName'].startswith(asked.get('prefix', ''))]
        # By name, and the newest first of those with one name.
        found = [self.told(f) for f in sorted(reversed(found), key=lambda f: f['fileName'])]
        return self.say(200, {'files': found, 'nextFileName': None, 'nextFileId': None})

    def b2_download_file_by_id(self, url, body):
        asked = self.asked(url, body)
        file = asked and FILES.get(asked['fileId'])
        if not asked or not self.may('readFiles', file and file['bucketId']):
            return None
        return self.say(200, file['body']) if file else self.say(404, {'code': 'not_found'})

    def b2_delete_file_version(self, url, body):
        asked = self.asked(url, body)
        file = asked and FILES.get(asked['fileId'])
        if not asked or not self.may('deleteFiles', file and file['bucketId']):
            return None
        if not file:
            return self.say(400, {'code': 'file_not_present'})
        if file['mode'] and file['until'] > time.time() * 1000:
            return self.say(401, {'code': 'access_denied'})
        del FILES[file['fileId']]
        return self.say(200, {'fileId': file['fileId'], 'fileName': file['fileName']})


ThreadingHTTPServer(('127.0.0.1', 8090), StandIn).serve_forever()
