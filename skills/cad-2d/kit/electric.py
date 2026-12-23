"""Currents, breaker and cable check, voltage drop for load tables. Planning aid: the responsible electrical engineer fixes the sizes.

AMPACITY: copper, one circuit, 30 °C air, multicore cable. IEC 60364-5-52 (KS C IEC 60364-5-52) Annex B, tables B.52.2 to B.52.5,
method B2 = in conduit or trunking on a wall, C = clipped to a wall. Taken from published copies of the tables that agree with
each other, not from the standard itself: compare with the standard before relying on a value.
"""
import math
import re

SIZES = (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300)
# (insulation, method, loaded conductors): amperes per size. XLPE = 90 °C (F-CV), PVC = 70 °C.
# HFIX single wires in conduit are read from the same multicore table: the table for single wires (B1) allows a little more, so this is the safe side
AMPACITY = {
    ('XLPE', 'B2', 2): (22, 30, 40, 51, 69, 91, 119, 146, 175, 221, 265, 305, 334, 384, 459, 532),
    ('XLPE', 'B2', 3): (19.5, 26, 35, 44, 60, 80, 105, 128, 154, 194, 233, 268, 300, 340, 398, 455),
    ('XLPE', 'C', 2): (24, 33, 45, 58, 80, 107, 138, 171, 209, 269, 328, 382, 441, 506, 599, 693),
    ('XLPE', 'C', 3): (22, 30, 40, 52, 71, 96, 119, 147, 179, 229, 278, 322, 371, 424, 500, 576),
    ('PVC', 'B2', 2): (16.5, 23, 30, 38, 52, 69, 90, 111, 133, 168, 201, 232, 258, 294, 344, 394),
    ('PVC', 'B2', 3): (15, 20, 27, 34, 46, 62, 80, 99, 118, 149, 179, 206, 225, 255, 297, 339),
    ('PVC', 'C', 2): (19.5, 27, 36, 46, 63, 85, 112, 138, 168, 213, 258, 299, 344, 392, 461, 530),
    ('PVC', 'C', 3): (17.5, 24, 32, 41, 57, 76, 96, 119, 144, 184, 223, 259, 299, 341, 403, 464),
}
BUNCHED = (1, .8, .7, .65, .6, .57, .54, .52, .5)                 # B.52.17: 1 to 9 loaded circuits touching in one conduit or bundle


def current(kw, pf=1.0, phases=3, volt=None):
    """Amperes of a load in kW (or of kVA with pf=1)."""
    return kw / pf * 1000 / (math.sqrt(3) * (volt or 380) if phases == 3 else volt or 220)


def ampacity(sq, phases=3, insulation='XLPE', method='B2', circuits=1, ambient=30):
    """Permissible current of the cable after grouping and ambient temperature."""
    base = AMPACITY[insulation, method, 3 if phases == 3 else 2][SIZES.index(sq)]
    hot = 90 if insulation == 'XLPE' else 70
    return base * BUNCHED[min(circuits, 9) - 1] * math.sqrt((hot - ambient) / (hot - 30))


def drop(amp, metres, sq, phases=3, volt=None):
    """(volts, percent) of voltage drop over the one-way length: 17.8 ohm·mm²/km copper × √3 (three phase) or × 2 (single phase, there and back).
    Power factor and reactance are left out, which errs on the safe side for ordinary sizes."""
    v = 17.8 * (math.sqrt(3) if phases == 3 else 2) * metres * amp / 1000 / sq
    return v, v / (volt or (380 if phases == 3 else 220)) * 100


# KEC 232.3.9, table 232.3-1, low-voltage supply: from the supply point to the appliance, so a feeder's own drop counts too
LIMIT_LIGHT, LIMIT_OTHER = 3, 5


def is_light(q):
    return q.get('light', bool(re.search('전등|조명|등기구|유도등', str(q.get('load', '')))))


def load_table(loads, method='B2', circuits=1, ambient=30, insulation='XLPE'):
    """loads: dicts no, load (a name with 전등 or 조명, or light=True, is held to the 3 % for lighting), kw, pf=1, phase='R'|'S'|'T'|'RST', at (breaker trip, A), breaker (text), sq, cable (text), m (length, optional).
    Returns dict(rows, header for s.table; feeders for panel_diagram(); phase = kVA per phase; kw; kva of the whole board (vector sums); amp = current of the fullest phase, which sizes the feeder; notes = what doesn't hold)."""
    rows, feeders, notes = [], [], []
    phase = {p: [0, 0] for p in 'RST'}                           # kW and kvar, so that loads of different power factor add up right
    long = any(q.get('m') for q in loads)
    for q in loads:
        kw, pf, ph = q.get('kw') or 0, q.get('pf', 1), q.get('phase', 'RST')
        three = 3 if ph == 'RST' else 1
        amp = current(kw, pf, three)
        iz = ampacity(q['sq'], three, q.get('insulation', insulation), method, circuits, ambient) if q.get('sq') else None
        for p in ph if ph in ('R', 'S', 'T', 'RST') else '':
            phase[p][0] += kw / len(ph)
            phase[p][1] += kw / len(ph) * math.tan(math.acos(pf))
        if kw and q.get('at') and amp > q['at']:
            notes.append(f"{q['no']}번 {q['load']}: 부하전류 {amp:.1f} A가 차단기 {q['at']} A보다 큼")
        if iz and q.get('at') and q['at'] > iz:
            notes.append(f"{q['no']}번 {q['load']}: 차단기 {q['at']} A가 전선 {q['sq']:g}sq의 허용전류 {iz:.0f} A보다 큼")
        fall = drop(amp, q['m'], q['sq'], three)[1] if q.get('m') and q.get('sq') else None
        most = LIMIT_LIGHT if is_light(q) else LIMIT_OTHER
        if fall and round(fall, 1) > most:
            notes.append(f"{q['no']}번 {q['load']}: 전압강하 {fall:.1f}%({'조명' if is_light(q) else '일반'} {most}%, KEC 232.3.9)")
        rows.append([q['no'], q['load'], ph if kw else '-', f'{kw:g}' if kw else '-', f'{pf:.2f}' if kw else '-', f'{amp:.1f}' if kw else '-', q.get('breaker', '-'), q.get('cable', '-') or '-', f'{iz:.0f}' if iz else '-']
                    + ([f'{fall:.1f}' if fall is not None else '-'] if long else []))
        feeders.append(dict(no=q['no'], load=q['load'], breaker=q.get('breaker', ''), cable=q.get('cable', ''), kva=round(kw / pf, 1) if kw else None, end=q.get('end', 'sld_out' if kw else None), then=q.get('then', ()),
                            kind=q.get('kind', 'sld_elb' if str(q.get('breaker', '')).startswith('ELB') else 'sld_mccb')))
    P, Q = (sum(q[i] for q in phase.values()) for i in (0, 1))
    kva = math.hypot(P, Q)
    phase = {p: math.hypot(*q) for p, q in phase.items()}
    header = ['회로', '용도', '상', 'kW', '역률', '전류(A)', '차단기', '전선', '허용(A)'] + (['강하(%)'] if long else [])
    for n in notes:
        print('참고:', n)
    return dict(rows=rows, header=header, feeders=feeders, phase=phase, kw=P, kva=kva, amp=current(max(phase.values()), 1, 1), notes=notes)
