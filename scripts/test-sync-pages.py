import json
from pathlib import Path
from subprocess import run
from sys import executable

root = Path(__file__).resolve().parents[1]
run([executable, str(root / 'scripts/sync-pages.py')], check=True)
site = root / '_site'
feed = json.loads((site / 'release.json').read_text(encoding='utf8'))
assert feed['retired'] and feed['website'] == 'https://play.bayaga.xyz/'
for name in ['index.html', '404.html']:
    page = (site / name).read_text(encoding='utf8')
    assert '0;url=' + feed['website'] in page
    assert 'releases/download/' not in page
