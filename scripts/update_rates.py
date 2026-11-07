#!/usr/bin/env python3
"""rates.json from Nerkh /all.  Usage: python scripts/update_rates.py response.json rates.json
Items are objects with a `current` field (numbers or numeric strings), grouped like data.<group>.<KEY>.current.
usd/eur -> top level, other currency codes -> currencies, gold group -> gold, everything -> prices."""
import json, re, sys, os, datetime
CRYPTO_KEYS = {'BTC','ETH','USDT','BNB','XRP','DOGE','TRX','ADA','SOL','LTC','TON'}
MAX_JUMP = 40  # percent

def to_num(c):
    if isinstance(c, bool): return None
    if isinstance(c, (int, float)): return float(c)
    try: return float(str(c).replace(',', '').strip())
    except Exception: return None

def collect(node, out, group=None):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, dict) and 'current' in v:
                n = to_num(v['current'])
                if n is not None: out.append((group or '', str(k), n))
            elif isinstance(v, (dict, list)): collect(v, out, k)
    elif isinstance(node, list):
        for it in node: collect(it, out, group)

def main(resp_path, out_path):
    items = []; collect(json.load(open(resp_path, encoding='utf-8')), items)
    os.makedirs('debug', exist_ok=True)
    open('debug/structure.txt', 'w', encoding='utf-8').write('\n'.join(f'{g}.{k} = {v:g}' for g, k, v in items))
    if not any(k.upper() == 'USD' for _, k, _ in items) or not any(k.upper() == 'EUR' for _, k, _ in items):
        sys.exit('::error::USD/EUR not found in response; rates.json left unchanged.')
    try: old = json.load(open(out_path, encoding='utf-8'))
    except Exception: old = {}
    new = json.loads(json.dumps(old)); new.setdefault('gold', {}); new.setdefault('currencies', {}); new.setdefault('prices', {})
    oldp = old.get('prices', {}); seen = set()
    for g, key, v in items:
        u = key.upper(); k = u.lower()
        if u in seen: continue
        seen.add(u); prev = oldp.get(u) or 0
        if v <= 0 or (prev and abs(v - prev) / prev * 100 > MAX_JUMP): print('REJECT', u, prev, '->', v); continue
        gl = g.lower()
        if u == 'USD': new['usd'] = round(v)
        elif u == 'EUR': new['eur'] = round(v)
        elif 'gold' in gl or 'coin' in gl and 'crypto' not in gl or u.startswith('SEKE'): new['gold'][k] = round(v)
        elif re.fullmatch(r'[A-Z]{3}', u) and u not in CRYPTO_KEYS and 'crypto' not in gl: new['currencies'][k] = round(v)
        new['prices'][u] = round(v) if v >= 100 else v
    new['date'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    json.dump(new, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('USD', new.get('usd'), '| EUR', new.get('eur'), '| gold', len(new['gold']), '| currencies', len(new['currencies']), '| all', len(new['prices']))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
