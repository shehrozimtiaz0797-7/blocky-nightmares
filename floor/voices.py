"""python voices.py OUTDIR : the few sentences (free Edge voice), only what this film needs"""
import asyncio,json,os,subprocess,sys,edge_tts
async def go():
    os.makedirs(sys.argv[1],exist_ok=True)
    for k,_,t in json.loads(subprocess.run([sys.executable,'finish.py','plan'],capture_output=True,text=True).stdout):
        for n in range(12):
            try:
                await edge_tts.Communicate(t,'en-US-AndrewNeural',rate='+12%').save(f'{sys.argv[1]}/{k}.mp3')
                if os.path.getsize(f'{sys.argv[1]}/{k}.mp3')>2000:break
            except Exception as e:print('again',k,str(e)[:60]);await asyncio.sleep(3)
        else:sys.exit('no voice for '+k)
asyncio.run(go())
