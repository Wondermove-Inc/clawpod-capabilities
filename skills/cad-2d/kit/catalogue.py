"""Every symbol on A3 sheets with the name to use (the small cross marks the point given to put()), and the same list as text."""
from pathlib import Path

from symbols import SYMBOLS, get_symbol

PAGES = [('가구·주거·학교·미용·운동', ['가구', '주거', '학교·학원', '미용·운동']), ('사무·매장·주방·위생', ['사무·매장', '주방', '위생', '건축']), ('병의원·공장·창고·외부', ['병의원·동물병원', '공장·창고', '외부']),
         ('문·창·전기·통신·소방', ['문·창', '전기 평면', '통신·CCTV', '소방·피난']), ('단선결선도·배관·계장', ['단선결선도', '배관·계장'])]


def catalogue(out='out'):
    from cadkit import Drawing
    d = Drawing(f'{out}/symbols', project='cadkit 기호', paper='A3', plot='color')
    for no, (title, names) in enumerate(PAGES, 1):
        s = d.sheet(f'S-{no}', title, block='poster', accent='#374151')
        v = s.view(scale='NTS')
        y, W, cw, ch = 0, 10, 38, 27
        for g in names:
            v.text(0, y + 1, g, 3.6, 'BL', bold=True)
            y -= 2
            for i, name in enumerate([n for n, q in SYMBOLS.items() if q['group'] == g]):
                if i and i % W == 0:
                    y -= ch
                cx, cy = (i % W + .5) * cw, y - 10
                sym = get_symbol(name, {})
                x0, y0, x1, y1 = sym.box
                k = min(26 / (x1 - x0), 16 / (y1 - y0), 1.7 if sym.paper else .012)
                px, py = cx - (x0 + x1) / 2 * k, cy - (y0 + y1) / 2 * k
                v.add('insert', sym.layer, sym=sym, at=(px, py), rot=0, sx=k, sy=k, pscale=False, name=name)
                for mx, my, t, h in sym.marks:
                    v.text(px + mx * k, py + my * k, t, h * k, real=True, layer=sym.layer)
                for a, b in ((1.1, 0), (0, 1.1)):
                    v.line((px - a, py - b), (px + a, py + b), layer='thin', color='#e11d48', lw=.18, z=3)
                v.text(cx, y - 20.5, name, 2.1, bold=True)
                v.text(cx, y - 24, sym.label, 1.8, color='#4b5563')
            y -= ch + 7
    return d.save(dwg=False, dxf=False, check=False)


def listing():
    """references/symbols.md: names, meaning, own sizes with their defaults."""
    import inspect
    out = ['# Symbols', '', "`v.put(name, x, y, face='S', …sizes)`. (back) = x, y is the middle of its back edge, put it on the wall; (centre) = x, y is its middle; (paper) = a sign in paper mm, same size at every scale. \"takes w×d\" = floor it covers in mm at its default sizes, chairs and door swings included, facing S; for E and W the two swap.",
           "Not here? `v.equip('레이저 가공기', x, y, w=2400, d=1500, face='S', no=3)` draws any equipment as a body with its name, size and front.", '']
    for _, names in PAGES:
        for g in names + (['기타'] if names[-1] == '배관·계장' else []):
            out += [f'## {g}', '']
            for n, q in SYMBOLS.items():
                if q['group'] == g:
                    p = ', '.join(f'{k}={v.default!r}' for k, v in list(inspect.signature(q['fn']).parameters.items())[1:] if v.default is not inspect.Parameter.empty and k not in ('k', 'm'))
                    b = get_symbol(n, {}).box
                    size = '' if q['paper'] else f', takes {b[2] - b[0]:.0f}×{b[3] - b[1]:.0f}'
                    out.append(f"- `{n}` {q['label']} ({'paper, ' if q['paper'] else ''}{'centre' if q['origin'] == 'center' else 'back'}{size})" + (f' {p}' if p else ''))
            out.append('')
    return '\n'.join(out)


if __name__ == '__main__':
    (Path(__file__).resolve().parents[1] / 'references/symbols.md').write_text(listing(), encoding='utf-8')
