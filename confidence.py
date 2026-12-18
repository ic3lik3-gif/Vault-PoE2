"""Advisory scan checks. Never alter quantities, prices or session transfers."""
from collections import Counter

LIMIT = .87

def totals(rows):
    counts = Counter()
    for name, qty, *_ in rows:
        if name and name != 'Unknown' and qty > 0:
            counts[name] += qty
    return counts

def suspicious(before, after):
    low, high = sorted((before, after))
    if high < 10 or not low:
        return False
    return high >= 4 * low or (high - low >= 100 and high >= 2 * low)

def compare(tab, rows):
    """Keep the original comparison through repeated reads of a flagged count."""
    old, new = totals(tab.get('rows', [])), totals(rows)
    previous = tab.get('check_qty', {})
    changed = {}
    for name in sorted(old.keys() | previous.keys()):
        before = previous.get(name, old[name])
        after = new[name]
        if suspicious(before, after) or (not after and (before >= 10 or (name == 'Divine Orb' and before))):
            changed[name] = before
    tab['check_qty'] = changed

def issues(tab):
    rows = tab['rows']
    counts = totals(rows)
    found = {}
    for name, before in tab.get('check_qty', {}).items():
        after = counts[name]
        if before == after:
            continue
        idx = next((i for i,r in enumerate(rows) if r[0] == name and r[1]), None)
        found['qty:'+name] = (idx, name, before, after, 'Large change' if after else 'No longer seen')
    for i, (name, qty, x, y, score, size) in enumerate(rows):
        if score < 0 or not qty:
            continue
        if name == 'Unknown' or score < LIMIT:
            ident = f'icon:{x}:{y}:{name}:{qty}:{int(score*10)}'
            reason = 'Unknown icon' if name == 'Unknown' else f'Weak match  {score:.1%}'.replace('.', ',')
            found[ident] = (i, name, None, qty, reason)
    return {k:v for k,v in found.items() if k not in tab.get('checked', [])}

def accept(tab, key):
    if key.startswith('qty:'):
        tab['check_qty'].pop(key[4:], None)
    else:
        tab.setdefault('checked', []).append(key)

def update(tab, rows):
    compare(tab, rows)
    tab['rows'] = rows
    if tab.get('checked'):
        checked = tab.pop('checked')
        tab['checked'] = sorted(set(checked).intersection(issues(tab)))
