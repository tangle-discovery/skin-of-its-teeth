"""Puts four published steel curves into bh_published.json.   python validation/saturation/fetch_curves.py

They come from the material library of FEMM, which has its own licence, so they are linked and not copied here.
The checks on the two car motors and own.py need them; nothing else does. The results they gave us are in own.json and comparison.json."""
import json, os, re, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); F = H + '/bh_published.json'; P = json.load(open(F))
WANT = {'M19': 'M-19 Steel', 'Hiperco-50 (FEMM)': 'Hiperco-50', 'Vanadium Permedur (FEMM)': 'Vanadium Permedur', 'Vanadium Permendur (FEMM)': 'Vanadium Permendur'}
for u in {P[k]['url'] for k in WANT}:
    text = urllib.request.urlopen(u, timeout=60).read().decode('utf8', 'replace')
    for block in re.split(r'<BeginBlock>', text)[1:]:
        name = re.search(r'<BlockName>\s*=\s*"([^"]*)"', block); n = re.search(r'<BHPoints>\s*=\s*(\d+)', block)
        for k, w in WANT.items():
            if name and n and name.group(1) == w and P[k]['url'] == u:
                rows = [list(map(float, x.split()[:2])) for x in block[n.end():].strip().splitlines()[:int(n.group(1))]]
                P[k]['B'] = [r[0] for r in rows]; P[k]['H'] = [r[1] for r in rows]; print(k, len(rows), 'points')
json.dump(P, open(F, 'w'), indent=1, ensure_ascii=False)
