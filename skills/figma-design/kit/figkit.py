"""figkit: write a finished FigCraft / Figma file from short Python.

    import sys; sys.path.insert(0, '/abs/path/to/figma-design/kit')
    from figkit import Kit, Deck
    k = Kit('butter', name='갓구움')
    k.screen('01 홈', k.text('오늘의 빵', 'h1'), k.button('예약하기', to='02 예약'), header=k.appbar('갓구움'))
    k.save('out/app.figcraft')          # + app.jsonl, app.fig, one PNG per frame, one overview per page

Everything stays native: colours and radii are variables with Light and Dark modes, every text has a text style, repeated
parts are components with instances, `to=` is a prototype link. Reference: references/kit.md, slides: references/slides.md.

    python3 figkit.py photos "ceramic workshop" out/photos      # free photos (CC0, public domain) of a subject, with a contact sheet
"""
import concurrent.futures as cf
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from art import Art
from core import Core, N, THEMES, contrast, mix  # noqa: F401
from deck import make
from parts import Parts


class Kit(Parts, Art, Core):
    pass


Deck = make(Kit)


def _get(url, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'photo-search/1.0'}), timeout=40).read()
        except urllib.error.HTTPError as error:
            if i == tries - 1 or error.code in (403, 404) or (error.code == 429 and 'openverse' in url):
                raise
        time.sleep(4)


def _stocksnap(query, count):
    """StockSnap photos (all CC0) through the Openverse search, which allows about ten searches a day per address."""
    q = urllib.parse.urlencode(dict(q=query, license='cc0', source='stocksnap', page_size=min(count, 20)))
    return [(r['url'], r['url'].split('/')[-1], 'CC0 1.0', r['foreign_landing_url']) for r in json.loads(_get('https://api.openverse.org/v1/images/?' + q))['results']]


def _commons(query, count):
    """Public domain and CC0 pictures on Wikimedia Commons."""
    q = urllib.parse.urlencode(dict(action='query', format='json', generator='search', gsrsearch=f'{query} haslicense:unrestricted', gsrnamespace=6, gsrlimit=50, prop='imageinfo', iiprop='url|extmetadata|mime|size', iiurlwidth=1280, iiextmetadatafilter='LicenseShortName'))
    for _ in range(4):
        answer = json.loads(_get('https://commons.wikimedia.org/w/api.php?' + q))
        if 'error' not in answer:
            break
        time.sleep(4)       # "search is too busy"
    else:
        raise OSError('the search is busy, try again in a minute')
    out = []
    for p in sorted(answer.get('query', {}).get('pages', {}).values(), key=lambda p: p['index']):
        i = p['imageinfo'][0]
        if i['mime'] in ('image/jpeg', 'image/png') and i['width'] >= 900:
            out.append((i.get('thumburl') or i['url'], f'{p["pageid"]}.{"png" if i["mime"].endswith("png") else "jpg"}', i['extmetadata'].get('LicenseShortName', {}).get('value', 'see page'), i['descriptionurl']))
    return out[:count]


def photos(query, folder, count=16):
    """Download free pictures (CC0 or public domain) for a plain English subject. Send only the subject, never a customer or project name."""
    folder, found, failed = Path(folder), [], 0
    for source in (_stocksnap, _commons):
        try:
            found = source(query, count)
        except urllib.error.HTTPError as error:
            print(f"{source.__name__[1:]}: " + ('the search limit for this network address is used up for today, not a problem with your words' if error.code == 429 and source is _stocksnap else f'busy or closed just now (HTTP {error.code})'))
            failed += 1
        except (OSError, ValueError, KeyError) as error:
            print(f'{source.__name__[1:]}: could not be reached ({error})')
            failed += 1
        if found:
            break
    if not found:
        print(('no photo source answered, so the words were not tried everywhere. Next: run the same line again in a minute (Wikimedia Commons is often only busy)' if failed else 'both sources know nothing for these words. Next: one or two broader English words')
              + '; or use clawpod-image-studio, ask the user for photos, or draw the subject itself (references/kit.md, Pictures)')
        return
    folder.mkdir(parents=True, exist_ok=True)

    def fetch(item):
        try:
            (folder / item[1]).write_bytes(_get(item[0]))
            return item
        except OSError:
            return None
    with cf.ThreadPoolExecutor(4) as pool:
        got = [i for i in pool.map(fetch, found) if i]
    (folder / 'CREDITS.txt').write_text('\n'.join(f'{name}  {licence}  {page}' for _, name, licence, page in got) + '\n', encoding='utf-8')
    subprocess.run(['montage', '-label', '%t', *[str(folder / i[1]) for i in got], '-geometry', '300x210+6+6', '-tile', '4x', str(folder / '_sheet.jpg')], capture_output=True)
    print(f'{len(got)} pictures in {folder}; look at _sheet.jpg and pick. Licence and source of each are in CREDITS.txt')


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'photos':
        photos(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
