"""Which item goes to which free slot: python fake/plan.py MOST ITEM DRY -> JSON list for the workflow. Only items with "ok": true, lowest n first, each once."""
import datetime as dt, glob, json, sys
most, only, dry = int(sys.argv[1] or 4), sys.argv[2].strip(), sys.argv[3] == 'true'
if dry: print(json.dumps([{'item': i, 'at': ''} for i in only.split(',') if i])); sys.exit()
now = dt.datetime.now(dt.timezone.utc); hist = json.load(open('history.json')); used = {h.get('story') for h in hist if h.get('videoId')}; taken = {h.get('publishAt') for h in hist if h.get('videoId')}
items = sorted((json.load(open(p)) for p in glob.glob('fake/items/*.json')), key=lambda x: (x.get('n', 999), x['id'])); free = []
for d in range(0, 3):
    for h in (2, 9, 11, 23):   # 10 AM, 5 PM, 7 PM, 7 AM Malaysia
        t = (now + dt.timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0); x = t.strftime('%Y-%m-%dT%H:%M:%SZ')
        if now + dt.timedelta(minutes=60) < t < now + dt.timedelta(hours=38) and x not in taken: free.append(x)
todo = [i['id'] for i in items if i.get('ok') and i['id'] not in used and (not only or i['id'] in only.split(','))]
print(json.dumps([{'item': a, 'at': b} for a, b in zip(todo, sorted(free))][:most]))
