#!/usr/bin/env python3
"""Convert a DeckTradr eBay-template CSV export into pokemon/cards.csv for the Card Vault.

Usage: python3 scripts/decktradr_to_cards.py <decktradr_export.csv> [pokemon/cards.csv]

- Duplicate rows (same SKU + price) are merged and their quantities summed.
- Condition comes from the [..] tag DeckTradr puts at the end of each title
  (e.g. "PSA 10", "CGC", "Near Mint").
- The url column is left blank: DeckTradr's template has no eBay item links.
  Fill it in (or let the eBay sync job do it) once cards are listed.
"""
import csv, re, sys
from collections import OrderedDict

def find(headers, *names):
    low = [h.strip().lower() for h in headers]
    for n in names:
        if n.lower() in low:
            return low.index(n.lower())
    raise SystemExit(f"Column not found: {names}")

def clean_name(n):
    n = re.sub(r'\s+-\s+[A-Za-z0-9/]+(?=\s*\(|$)', '', n.strip())   # "Magikarp - 203/193"
    n = re.sub(r'\s+#[A-Za-z0-9/]+(?=\s*\(|$)', '', n)              # "Pikachu ex #48"
    return n.strip()

def main(src, dst):
    with open(src, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.reader(f))
    H = rows[0]
    i = dict(sku=find(H, 'CustomLabel'), title=find(H, '*Title'),
             name=find(H, '*C:Card Name'), set=find(H, '*C:Set'),
             num=find(H, '*C:Card Number'), price=find(H, '*StartPrice'),
             qty=find(H, '*Quantity'), pic=find(H, 'PicURL'),
             lang=find(H, '*C:Language'))
    cards = OrderedDict()
    for r in rows[1:]:
        if len(r) < len(H) or not r[i['name']].strip():
            continue
        try:
            price = round(float(r[i['price']]), 2)
        except ValueError:
            continue
        cond = re.search(r'\[([^\]]+)\]\s*$', r[i['title']])
        key = (r[i['sku']].strip(), price)
        qty = int(r[i['qty']] or 1)
        if key in cards:
            cards[key]['quantity'] += qty
            continue
        pic = r[i['pic']].strip()
        cards[key] = dict(
            name=clean_name(r[i['name']]), set=r[i['set']].strip(),
            number=r[i['num']].strip(), price=f"{price:.2f}",
            image=pic if pic.startswith('https://') else '',
            url='', condition=cond.group(1).strip() if cond else '',
            language=r[i['lang']].strip(), quantity=qty, sku=key[0])
    out = sorted(cards.values(), key=lambda c: -float(c['price']))
    with open(dst, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['name','set','number','price','image','url',
                                          'condition','language','quantity','sku'])
        w.writeheader(); w.writerows(out)
    print(f"{len(rows)-1} rows -> {len(out)} unique cards -> {dst}")
    for c in out[:8]:
        print(f"  ${c['price']:>7}  {c['name']} | {c['set']} #{c['number']} | {c['condition']} | {c['language']}")

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'pokemon/cards.csv')
