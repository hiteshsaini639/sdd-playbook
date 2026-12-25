"""Stands in for the outside store (Backblaze B2's calls) and for the watcher, on
127.0.0.1:8090. A key does only what it holds, and an upload answers with what arrived.

In /tmp/work: "requests" holds all it was sent, a line of JSON each, and "store" the files it
keeps. "answers" makes the store misbehave, a line for each try, used up in order; one that
starts with "always " stays. "watcher" set to "silent" leaves a signal without an answer, and
a file named "slow" makes every answer late."""
import base64
import hashlib
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

BASE = 'http://127.0.0.1:8090'
WORK = '/tmp/work'
KEYS = {'server': ('server-secret-key', ['writeFiles'])}
BUCKETS = {'b1': {}}


def read(name):
    try:
        with open(f'{WORK}/{name}') as f:
            return f.read()
    except FileNotFoundError:
        return ''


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

    def may(self, capability):
        held = KEYS.get(self.headers.get('Authorization', '').removeprefix('token-'), (None, []))[1]
        if capability in held:
            return True
        self.say(401, {'code': 'unauthorized'})
        return False

    def any(self):
        url = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        signal = url.path.startswith('/ping/')
        with open(f'{WORK}/requests', 'a') as f:
            shown = body.decode('latin1') if signal else len(body)
            f.write(json.dumps({'at': time.time(), 'path': self.path, 'headers': dict(self.headers), 'body': shown}) + '\n')
        if os.path.exists(f'{WORK}/slow'):
            time.sleep(0.15)
        if signal:
            return time.sleep(3) if read('watcher').strip() == 'silent' else self.say(200, b'OK')
        call = getattr(self, url.path.rsplit('/', 1)[-1], None) if '/b2_' in url.path else None
        return call(url, body) if call else self.say(404, {'code': 'not_found'})

    do_GET = do_POST = any

    def b2_authorize_account(self, url, body):
        StandIn.trouble = next_answer()
        if self.trouble == 'hangup':
            return None
        user, _, secret = base64.b64decode(self.headers['Authorization'].removeprefix('Basic ')).decode().partition(':')
        if KEYS.get(user, (None,))[0] != secret:
            return self.say(401, {'code': 'unauthorized'})
        return self.say(200, {'accountId': 'acc', 'authorizationToken': f'token-{user}', 'apiInfo': {'storageApi': {'apiUrl': BASE}}})

    def b2_get_upload_url(self, url, body):
        if self.trouble == 'garbage':
            return self.say(200, b'<html>Back soon</html>')
        if not self.may('writeFiles'):
            return None
        if parse_qs(url.query)['bucketId'][0] not in BUCKETS:
            return self.say(400, {'code': 'bad_bucket_id'})
        return self.say(200, {'uploadUrl': f'{BASE}/b2_upload_file', 'authorizationToken': 'upload-token'})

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
        path = f"{WORK}/store/{unquote(self.headers['X-Bz-File-Name'])}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(body)
        size = len(body) - (self.trouble == 'short')
        return self.say(200, {'contentLength': size, 'contentSha1': hashlib.sha1(body).hexdigest()})


ThreadingHTTPServer(('127.0.0.1', 8090), StandIn).serve_forever()
