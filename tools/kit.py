"""Deterministic source and offline reading kit. Requires a clean frozen Git tree."""
import argparse
import hashlib
import subprocess
import zipfile
from pathlib import Path

from commons_engine import encode

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def build(output):
    if git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('tracked files differ from the committed snapshot')
    names = sorted(name for name in git('ls-files', '-z').decode().split('\0')
                   if name and not name.startswith('.github/'))
    # Read committed bytes in a single archive so checkout EOL settings cannot affect results.
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(git('archive', '--format=zip', 'HEAD'))) as source:
        members = {name: source.read(name) for name in names}
    members['BUILD.json'] = encode(dict(revision=git('rev-parse', 'HEAD').decode().strip(),
                                        status='candidate', publication=False))
    members['SHA256SUMS'] = ''.join(
        hashlib.sha256(data).hexdigest() + '  ' + name + '\n'
        for name, data in sorted(members.items())).encode()
    with zipfile.ZipFile(output, 'x') as archive:
        for name, data in sorted(members.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    print(hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('output', type=Path)
    build(cli.parse_args().output)
