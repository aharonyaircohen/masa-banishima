"""Regenerate the share image from design/social-card.html (Chrome + Pillow)."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CHROME = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
if not CHROME:
    raise SystemExit('Set CHROME to the path of an installed Chrome or Chromium executable.')
with tempfile.TemporaryDirectory(prefix='social-card-') as temp:
    folder = Path(temp)
    png = folder / 'card.png'
    options = ['--no-sandbox'] if getattr(os, 'geteuid', lambda: -1)() == 0 else []
    subprocess.run([CHROME, '--headless', '--disable-dev-shm-usage', '--disable-background-networking', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1200,630', '--virtual-time-budget=2500', f'--user-data-dir={folder / "profile"}', f'--screenshot={png}', *options, (ROOT / 'design/social-card.html').as_uri()], check=True, timeout=25, capture_output=True)
    with Image.open(png) as source:
        assert source.size == (1200, 630), source.size
        out = ROOT / 'assets/social-card.jpg'
        source.convert('RGB').save(out, format='JPEG', quality=90, optimize=True)
    print(f'{out.name}: 1200 x 630 px, {out.stat().st_size} bytes')
