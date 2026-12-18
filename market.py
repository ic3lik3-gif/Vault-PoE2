import requests, concurrent.futures as cf, json, pathlib, hashlib, time
import os
root=pathlib.Path(os.environ['LOCALAPPDATA'])/'VaultPoE2'/'data'
icons=root/'icons'
icons.mkdir(parents=True,exist_ok=True)
default='Conquerors of Wraeclast'
def getpath(url):return icons/(hashlib.sha256(url.encode()).hexdigest()[:20]+'.webp')
def fetch(url):
    p=getpath(url)
    if p.exists() or not url.startswith('https://assets.poe.ninja/'):return
    try:
        r=requests.get(url,timeout=10)
        r.raise_for_status()
        if r.content[:4] in (b'RIFF',b'\x89PNG'):p.write_bytes(r.content)
    except requests.RequestException:pass
def save(p,d):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d),encoding='utf8')
    tmp.replace(p)
def cache(league):return root/(hashlib.sha256(league.encode()).hexdigest()[:16]+'.json')
def update(league):
    listing={}
    for cat in 'Currency Essences Breach Ritual Delirium Expedition Verisium Forgemarks Abyss Fragments Runes SoulCores Idols'.split():
        try:
            r=requests.get('https://poe.ninja/poe2/api/economy/exchange/current/overview',params={'league':league,'type':cat},timeout=12)
            r.raise_for_status()
            d=r.json()
        except requests.RequestException:
            if cat=='Currency':raise
            continue
        if d['core']['primary']!='divine' and d['lines']:raise ValueError('Unexpected exchange base')
        rates={i['id']:i['primaryValue'] for i in d['lines']}
        for i in d['items']:
            if i.get('image') and i['id'] in rates:listing[i['name']]=[rates[i['id']],i['image'],cat]
    if 'Divine Orb' not in listing:raise ValueError('No divine exchange data for this league')
    with cf.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,set(i[1] for i in listing.values())))
    save(cache(league),dict(league=league,when=time.time(),items=listing))
    return listing
