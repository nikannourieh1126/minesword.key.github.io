#!/usr/bin/env python3
"""به‌روزرسانی rates.json از پاسخ API نرخ (Nerkh).  استفاده:  python scripts/update_rates.py response.json rates.json
پاسخ را آبجکت‌هایی که فیلد عددی `current` دارند می‌خوانیم؛ ارزها→currencies، طلا/سکه→gold، همه‌چیز→prices."""
import json, re, sys, datetime
CRYPTO = {'BTC','ETH','USDT','BNB','XRP','DOGE','TRX','ADA','SOL','LTC','TON'}
GOLD = re.compile(r'GOLD|COIN|SEKE|SEKKE|EMAMI|BAHAR|AZADI|MESGHAL|MITHQAL|MESQAL|OUNCE|GERAMI|NIM|ROB', re.I)
MAX_JUMP = 40  # درصد؛ تغییر بیشتر رد می‌شود

def collect(node, out, key=None):
    if isinstance(node, dict):
        c = node.get('current')
        if key and isinstance(c, (int, float)) and not isinstance(c, bool): out[str(key)] = c
        for k, v in node.items():
            if isinstance(v, (dict, list)): collect(v, out, k)
    elif isinstance(node, list):
        for it in node:
            k = next((it.get(x) for x in ('key', 'symbol', 'code', 'name') if isinstance(it, dict) and it.get(x)), key)
            collect(it, out, k)

def main(resp_path, out_path):
    found = {}; collect(json.load(open(resp_path, encoding='utf-8')), found)
    if not found.get('USD') or not found.get('EUR'):
        sys.exit('::error::USD/EUR در پاسخ پیدا نشد؛ rates.json بدون تغییر ماند.')
    try: old = json.load(open(out_path, encoding='utf-8'))
    except Exception: old = {}
    new = json.loads(json.dumps(old)); new.setdefault('gold', {}); new.setdefault('currencies', {}); new['prices'] = {}
    oldp = old.get('prices', {})
    def ok(u, v):  # رد جهش غیرعادی نسبت به مقدار قبلی
        prev = oldp.get(u) or 0
        if v <= 0 or (prev and abs(v - prev) / prev * 100 > MAX_JUMP): print('REJECT', u, prev, '->', v); return False
        return True
    for key, v in sorted(found.items()):
        u = key.upper(); k = u.lower()
        if not ok(u, v):
            if u in oldp: new['prices'][u] = oldp[u]
            continue
        if u == 'USD': new['usd'] = round(v)
        elif u == 'EUR': new['eur'] = round(v)
        elif re.fullmatch(r'[A-Z]{3}', u) and u not in CRYPTO: new['currencies'][k] = round(v)
        elif GOLD.search(u): new['gold'][k] = round(v)
        new['prices'][u] = v
    new['date'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    json.dump(new, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('USD', new.get('usd'), '| EUR', new.get('eur'), '| gold', len(new['gold']), '| currencies', len(new['currencies']), '| all', len(new['prices']))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
