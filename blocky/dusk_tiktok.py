"""Welcome to Duskville (the owner's own channel, films made in empire-maps-pipeline/dusk): schedules every planned film on TikTok through the Buffer account that also holds Would You Survive.
Only the channel "welcometoduskville" is used. Ledger: dusk-tiktok.json {item: {post, at}}; a film is never sent twice."""
import datetime as dt, json, os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tiktok
L = 'dusk-tiktok.json'
sh = lambda *a: subprocess.run(a, check=True)
def main():
    led = json.load(open(L)) if os.path.exists(L) else {}; now = dt.datetime.now(dt.timezone.utc)
    slots = json.load(urllib.request.urlopen('https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/main/dusk/state.json?t=%d' % now.timestamp(), timeout=40))['slots']
    ch = [c for c in tiktok.channels() if str(c.get('service', '')).lower() == 'tiktok' and str(c.get('name', '')).lower() == 'welcometoduskville']
    if not ch: sys.exit('welcometoduskville is not in this Buffer account')
    for at, r in slots.items():          # 2 Jan 2027: a planned post follows when the film gets another time
        p = led.get(r['item']); f = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        if not p or p['at'] == at or f(p['at']) < now + dt.timedelta(minutes=15) or f(at) < now + dt.timedelta(minutes=15): continue
        q = tiktok.q; text = '%s\n\n%s\n\n#animatedstory #mystery #scarystory #plottwist #storytime #duskville' % (r['title'].replace(' #shorts', ''), r['hook'])
        res = tiktok.gql('mutation { editPost(input: { id: %s, text: %s, schedulingType: automatic, assets: [ { video: { url: %s } } ], mode: customScheduled, dueAt: %s }) { ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }' % (q(p['post']), q(text), q(r['url']), q(at)))['editPost']
        if not res.get('post'): print('RESULT not moved', r['item'], res); continue
        p['at'] = at; print('RESULT TikTok moved', r['item'], res['post'], flush=True); json.dump(led, open(L, 'w'), indent=1); sh('git', 'add', L); sh('git', 'commit', '-qm', 'Duskville TikTok: another time for ' + r['item'])
        sh('git', 'pull', '-q', '--rebase', 'origin', 'main'); sh('git', 'push', '-q', 'origin', 'HEAD:main')
    for at, r in sorted(slots.items()):
        t = dt.datetime.fromisoformat(at.replace('Z', '+00:00'))
        if r['item'] in led or not r.get('url') or t < now - dt.timedelta(hours=20): continue
        due = max(t, now + dt.timedelta(minutes=10)).strftime('%Y-%m-%dT%H:%M:%SZ'); text = '%s\n\n%s\n\n#animatedstory #mystery #scarystory #plottwist #storytime #duskville' % (r['title'].replace(' #shorts', ''), r['hook']); q = tiktok.q
        res = tiktok.gql('mutation { createPost(input: { text: %s, channelId: %s, schedulingType: automatic, assets: [ { video: { url: %s } } ], mode: customScheduled, dueAt: %s }) { ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }' % (q(text), q(ch[0]['id']), q(r['url']), q(due)))['createPost']
        if res.get('message'): print('RESULT refused', r['item'], res['message']); break          # for example the limit of planned posts: the next run goes on
        led[r['item']] = {'post': res['post']['id'], 'at': due}; print('RESULT TikTok', r['item'], res['post'], flush=True)
        json.dump(led, open(L, 'w'), indent=1); sh('git', 'add', L); sh('git', 'commit', '-qm', 'Duskville TikTok: ' + r['item'])
        for n in range(4):
            if subprocess.run(['git', 'push', '-q', 'origin', 'HEAD:main']).returncode == 0: break
            sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
        else: sys.exit('ledger not saved')
    print('RESULT done,', len(led), 'sent so far')
if __name__ == '__main__': main()
