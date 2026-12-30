"""Run one already-served Flash model on the published prompt. Paid inference."""
import http.server
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent
ENDPOINT = 'https://api.fireworks.ai/inference/v1/chat/completions'


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python replay.py MODEL_ID NEW_OUTPUT_DIRECTORY')
    model, destination = sys.argv[1:]
    key = os.environ.pop('FIREWORKS_API_KEY')
    local = secrets.token_urlsafe(32)
    lock = threading.Lock()
    used = 0

    class Relay(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            nonlocal used
            if self.path != '/v1/chat/completions' or self.headers.get('Authorization') != 'Bearer ' + local:
                return self.send_error(403)
            req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            if req.get('model') != model:
                return self.send_error(400)
            with lock:
                if used >= 150:
                    return self.send_error(403, 'Benchmark request limit')
                used += 1
            req['reasoning_effort'] = 'xhigh'
            request = urllib.request.Request(ENDPOINT, json.dumps(req).encode(), {
                'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(request, timeout=900) as response:
                    self.send_response(response.status)
                    self.send_header('Content-Type', response.headers['Content-Type'])
                    self.end_headers()
                    for line in response:
                        self.wfile.write(line)
            except urllib.error.HTTPError as error:
                self.send_error(error.code)

    os.umask(0o077)
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=False)
    work = root / 'scene'
    work.mkdir()
    prompt = (HERE.parents[1] / 'prompts/cable-car.txt').read_bytes()
    (work / 'prompt.txt').write_bytes(prompt)
    cfg = json.loads((HERE / 'opencode.template.json').read_text())
    provider = cfg['provider']['sf']
    provider['models'][model] = provider['models'].pop('MODEL_ID')
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Relay) as server:
        provider['options'] = dict(baseURL=f'http://127.0.0.1:{server.server_port}/v1', apiKey=local)
        config = work / 'opencode.json'
        config.write_text(json.dumps(cfg))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = dict(os.environ, TMPDIR=str(work) + '/', OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX='65536')
        env['PATH'] = '/Applications/Blender.app/Contents/MacOS:' + env['PATH']
        try:
            with (root / 'events.jsonl').open('wb') as events:
                subprocess.run(['opencode','run','--auto','--pure','--format','json','-m','sf/'+model],
                               input=prompt, cwd=work, env=env, stdout=events, check=True)
        finally:
            server.shutdown()
            config.unlink(missing_ok=True)
            print(f'Forwarded {used} requests')


if __name__ == '__main__':
    main()
