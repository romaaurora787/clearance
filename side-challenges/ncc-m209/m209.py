"""M-209 cipher machine. Reciprocal: the same call encrypts and decrypts.

python m209.py "<pins w1>,<pins w2>,...,<pins w6>" "<lugs>" <start AAAAAA> <text> [--decrypt]
  pins:  active pin letters per wheel, e.g. "ABDHIKMNSTVW,ADEGJKLORSUX,..." (empty = none active)
  lugs:  27 bars as "a-b" pairs, 0 = no lug, "*n" repeats: "1-0 2-0*4 0-3*6 0-4*2 0-5 0-6*2 3-6*2 4-5 2-6 1-3*4 1-4 1-6"
"""
import sys

WHEELS = ['ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'ABCDEFGHIJKLMNOPQRSTUVXYZ', 'ABCDEFGHIJKLMNOPQRSTUVX',
          'ABCDEFGHIJKLMNOPQRSTU', 'ABCDEFGHIJKLMNOPQRS', 'ABCDEFGHIJKLMNOPQ']
OFFSETS = [15, 14, 13, 12, 11, 10]  # the pin that is read sits this far past the letter in the window


def parse_lugs(spec):
    bars = []
    for tok in spec.replace(',', ' ').split():
        pair, _, n = tok.partition('*')
        a, b = (int(x) for x in pair.split('-'))
        bars += [(a, b)] * int(n or 1)
    if len(bars) > 27:
        raise ValueError(f'at most 27 bars, got {len(bars)}')
    return bars + [(0, 0)] * (27 - len(bars))  # unlisted bars are neutral


def run(text, pins, lugs, start='AAAAAA', decrypt=False):
    bars = parse_lugs(lugs) if isinstance(lugs, str) else lugs
    pos = [w.index(s) for w, s in zip(WHEELS, start.upper())]
    letters = [c for c in text.upper().replace(' ', '' if decrypt else 'Z') if c.isalpha()]
    out = []
    for ch in letters:
        live = [WHEELS[i][(pos[i] + OFFSETS[i]) % len(WHEELS[i])] in pins[i].upper() for i in range(6)]
        k = sum(1 for a, b in bars if (a and live[a - 1]) or (b and live[b - 1]))
        out.append(chr((25 + k - (ord(ch) - 65)) % 26 + 65))
        pos = [(p + 1) % len(w) for p, w in zip(pos, WHEELS)]
    s = ''.join(out)
    return s.replace('Z', ' ') if decrypt else ' '.join(s[i:i + 5] for i in range(0, len(s), 5))


if __name__ == '__main__':
    if len(sys.argv) >= 5:
        pins = (sys.argv[1].split(',') + [''] * 6)[:6]
        print(run(' '.join(a for a in sys.argv[4:] if a != '--decrypt'), pins, sys.argv[2], sys.argv[3],
                  '--decrypt' in sys.argv))
    else:  # self-check
        lugs = '1-0*2 2-0*4 0-3*6 0-4*2 0-5 0-6*2 3-6*2 4-5 2-6 1-3*4 1-4 1-6'
        pins = ['ABDHIKMNSTVW', 'ADEGJKLORSUX', 'ABGHJLMNRSTUX', 'CEFHIMNPSTU', 'BDEFHIMNPS', 'ABDHKNOQ']
        none = ['' for _ in range(6)]
        assert run('A', none, lugs) == 'Z'           # no pin active: shift 0, A -> Z
        every = [w for w in WHEELS]
        assert run('A', every, '1-2*27') == 'A'      # all 27 bars kick: shift 27 = 1, A -> A
        c = run('ATTACK AT DAWN', pins, lugs, 'GAAAAA')
        assert run(c, pins, lugs, 'GAAAAA', decrypt=True).strip() == 'ATTACK AT DAWN', c
        # published example from the m209 library docs (m209.readthedocs.io)
        doc = ['FGIKOPRSUVWYZ', 'DFGKLMOTUY', 'ADEFGIORTUVX', 'ACFGHILMRSU', 'BCDEFJKLPS', 'EFGHIJLMNP']
        assert run('THE PIZZA HAS ARRIVED', doc, '1-0 2-0*2 0-3 0-5*3 0-6 2-4 3-6', 'FFEGJP') == 'QBCHU WCCDI YFNCH LOZJY G'
        print('ok', c)
