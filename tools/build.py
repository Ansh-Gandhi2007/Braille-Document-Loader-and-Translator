"""Build an installable .nvda-addon ZIP using only the standard library."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED


def build():
    root = Path(__file__).resolve().parents[1]
    output = root / 'dist' / 'nemethEditor-0.1.0.nvda-addon'
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for path in sorted((root / 'addon').rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
                archive.write(path, path.relative_to(root / 'addon'))
    print(output)
    return output


if __name__ == '__main__':
    build()
