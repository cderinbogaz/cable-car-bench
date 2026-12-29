"""Check the published prompt, coverage, costs and decoded video counts."""
from pathlib import Path
from decimal import Decimal
import csv
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[1]
meta = json.loads((root / 'prompts/run.json').read_text())
prompt = (root / 'prompts/cable-car.txt').read_bytes()
assert hashlib.sha256(prompt).hexdigest() == meta['prompt_sha256']
with (root / 'results/runnerhut.csv').open() as f:
    jobs = list(csv.DictReader(f))
local = {'astra': set(range(1, 190)), 'glm': set(range(1, 15))}
for frames in local.values():
    frames.update([229, 307])
assert sum(map(len, local.values())) == 207
for job in jobs:
    block = set(range(int(job['first']), int(job['last']) + 1))
    assert len(block) == int(job['frames'])
    frames = local[job['model']]
    if job['purpose'] == 'check':
        assert block == {229}
        continue
    assert frames.isdisjoint(block)
    frames.update(block)
assert all(frames == set(range(1, 308)) for frames in local.values())
print('RunnerHut USD', sum(Decimal(row['cost_usd']) for row in jobs))
for name in ['astra', 'glm', 'comparison']:
    video = root / 'media' / (name + '.mp4')
    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams',
        '-of', 'json', str(video)]))['streams']
    assert len(streams) == 1
    v = streams[0]
    assert v['nb_read_frames'] == '307' and v['r_frame_rate'] == '30/1'
    size = (2560, 800) if name == 'comparison' else (1280, 720)
    assert (v['width'], v['height']) == size
    print(name, 'OK')
