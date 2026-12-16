"""Check Markdown targets, offline resources and packaged checksums without a network."""
import base64
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
raw = 'https://raw.githubusercontent.com/mrdaynish/VAPTForge/main/'
paths = [*root.glob('*.md'), *root.glob('docs/*.md'), *root.glob('case-studies/*.md')]
links = 0
for source in paths:
    for href in re.findall(r'\]\(([^)]+)\)', source.read_text(encoding='utf-8')):
        if href.startswith(raw):
            target = root / href[len(raw):]
        elif href.startswith(('https://','http://')):
            continue
        else:
            path, _, fragment = href.partition('#')
            target = source.parent / path if path else source
            if fragment:
                headings = re.findall(r'^#+ (.+)$', target.read_text(encoding='utf-8'), re.M)
                ids = [re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings]
                assert fragment in ids, (source, href)
        assert target.is_file(), (source, href)
        links += 1

guide = root / 'docs/VAPTForge-Guide.html'
with ZipFile(guide.with_suffix('.zip')) as archive:
    assert archive.read(guide.name) == guide.read_bytes()
page = guide.read_text(encoding='utf-8')
ids = set(re.findall(r' id="([^"]+)"', page))
assert set(re.findall(r'href="#([^"]+)"', page)) <= ids
images = re.findall(r'src="data:image/png;base64,([^"]+)"', page)
assert images and all(base64.b64decode(i, validate=True).startswith(b'\x89PNG') for i in images)
assets = re.findall(r'download="([^"]+)" href="data:[^,]+,([^"]+)"', page)
for name, data in assets:
    matches = [p for folder in ['case-studies','downloads','tests/fixtures'] for p in (root/folder).rglob(name)]
    assert len(matches)==1 and matches[0].read_bytes()==base64.b64decode(data,validate=True), name
for file in [*root.glob('downloads/*.sha256'),root/'downloads/linux/SHA256SUMS']:
    for line in file.read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((file.parent/name).read_bytes()).hexdigest() == digest, name
print(f'OK: {links} links, {len(images)} images, {len(assets)} embedded downloads, guide ZIP and installer checksums')
