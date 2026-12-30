"""Small tools of the choice Shorts:
  python choice/tools.py voice ITEM.json OUT_DIR      Edge voice with the time of every word
  python choice/tools.py plan MOST ITEM DRY           which items go to which free slot (JSON for the workflow). Only items with "ok": true, lowest "n" first, each once
  python choice/tools.py save ID                      put the uploaded video into history-wys.json on main (safe when two finish together)
"""
import sys
CMD = sys.argv.pop(1)

if CMD == 'voice':
    import asyncio, json, os, sys, time, edge_tts
    it = json.load(open(sys.argv[1])); L = [s['text'] for s in it['shots']]; O = sys.argv[2].rstrip('/') + '/'; os.makedirs(O, exist_ok=True)
    async def go(voice):
        out = []
        for i, t in enumerate(L):
            w = []
            with open(O + 's%d.mp3' % i, 'wb') as f:
                async for c in edge_tts.Communicate(t, voice, rate=it.get('rate', '+18%' if it.get('style') == 'fake' else '+10%'), pitch=it.get('pitch', '+4Hz' if it.get('style') == 'fake' else '+0Hz'), boundary='WordBoundary').stream():
                    if c['type'] == 'audio': f.write(c['data'])
                    elif c['type'] == 'WordBoundary': w.append([c['text'], c['offset'] / 1e7, c['duration'] / 1e7])
            assert w, 'no words in line %d' % i
            out.append({'text': t, 'words': w})
        json.dump(out, open(O + 'words.json', 'w'))
    for v in (['en-US-BrianMultilingualNeural'] * 3 if it.get('style') == 'fake' else [it['voice']] if it.get('voice') else []) + ['en-US-ChristopherNeural'] * 3 + ['en-US-EricNeural', 'en-US-BrianNeural', 'en-US-GuyNeural'] * 2:
        try: asyncio.run(go(v)); print('voice', v); break
        except Exception as e: print(v, type(e).__name__, str(e)[:100]); time.sleep(8)
    else: raise SystemExit('no voice')

if CMD == 'plan':
    import datetime as dt, glob, json, os, sys
    most, only, dry = int(sys.argv[1] or 4), sys.argv[2].strip(), sys.argv[3] == 'true'
    now = dt.datetime.now(dt.timezone.utc); hist = json.load(open('history-wys.json')); used = {h['story'] for h in hist if h.get('videoId')}
    items = sorted((json.load(open(p)) for p in glob.glob('choice/items/*.json')), key=lambda x: (x.get('n', 999), x['id']))
    if dry: print(json.dumps([{'item': i, 'at': ''} for i in only.split(',') if i])); sys.exit()
    taken = {h['publishAt'] for h in hist if str(h.get('story', '')).startswith('wyc-') and h.get('publishAt')}; sl = json.load(open('phone/slots.json')); free = []
    for d in range(-1, 3):
        day = (now + dt.timedelta(hours=8, days=d)).strftime('%Y-%m-%d'); S = sl.get(day, sl['default'])
        for n in '1234':
            x = S[n]; x = x if len(x) > 12 else day + x; t = dt.datetime.fromisoformat(x.replace('Z', '+00:00'))
            if now + dt.timedelta(minutes=50) < t < now + dt.timedelta(hours=38) and x not in taken: free.append(x)
    todo = [i['id'] for i in items if i.get('ok') and i['id'] not in used and (not only or i['id'] in only.split(','))]
    print(json.dumps([{'item': a, 'at': b} for a, b in zip(todo, sorted(set(free)))][:most]))
    print('left in stock after this:', max(0, len(todo) - min(len(free), most)), file=sys.stderr)

if CMD == 'save':
    import base64, json, os, sys, time, urllib.error, urllib.request
    HIST = os.environ.get('HIST', 'history-wys.json'); sid = sys.argv[1]; mine = [h for h in json.load(open(HIST)) if h.get('story') == sid and h.get('videoId')]
    if not mine: raise SystemExit('nothing new to save')
    u = 'https://api.github.com/repos/%s/contents/%s' % (os.environ['GITHUB_REPOSITORY'], HIST); H = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json'}
    for i in range(8):
        cur = json.load(urllib.request.urlopen(urllib.request.Request(u + '?ref=main', headers=H))); h = json.loads(base64.b64decode(cur['content']))
        if any(x.get('story') == sid and x.get('videoId') for x in h): print('already saved'); break
        h.append(mine[-1]); body = json.dumps({'message': 'history: ' + sid, 'sha': cur['sha'], 'branch': 'main', 'content': base64.b64encode(json.dumps(h, indent=1, ensure_ascii=False).encode()).decode()}).encode()
        try: urllib.request.urlopen(urllib.request.Request(u, body, H, method='PUT')); print('saved', mine[-1]); break
        except urllib.error.HTTPError as e: print('retry', i, e.code); time.sleep(3 + 4 * i)
    else: raise SystemExit('could not save')
