import json, sys
for l in open(sys.argv[1] if len(sys.argv) > 1 else 'raw.jsonl'):
    d = json.loads(l); pd = d.get('pdp', {})
    print(d['times_recommended'], d['brand'], '|', d['name'][:50], '|', d['mkt'], d['status'], d.get('score'), '|',
          d.get('card_name', '')[:70], '|', d.get('card_shop'), d.get('card_price'), '|', pd.get('shop'), pd.get('os'), pd.get('price'))
