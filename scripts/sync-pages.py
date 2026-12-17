from pathlib import Path
from shutil import copyfile

if __name__ == '__main__':
    repo = Path(__file__).resolve().parents[1]
    output = repo / '_site'
    output.mkdir(exist_ok=True)
    for name in ['index.html', 'release.json']:
        copyfile(repo / name, output / name)
    copyfile(repo / 'index.html', output / '404.html')
