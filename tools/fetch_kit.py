# Fetch the free Standard tier of Quaternius "Universal Base Characters" from its original page on itch.io,
# using the same steps a browser takes for a free (name your own price, minimum 0) download. Runs on the
# GitHub runner only. Usage: python3 fetch_kit.py OUTDIR
import http.cookiejar, json, os, re, sys, urllib.parse, urllib.request

PAGE = 'https://quaternius.itch.io/universal-base-characters'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [('User-Agent', 'Mozilla/5.0 (X11; Linux x86_64) render-runner'), ('Referer', PAGE)]

def get(url, data=None, xhr=False):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, body)
    if xhr: req.add_header('X-Requested-With', 'XMLHttpRequest')
    with op.open(req, timeout=120) as r:
        return r.read()

html = get(PAGE).decode('utf-8', 'ignore')
csrf = re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)
lic = re.findall(r'Asset license</td><td><a[^>]*>([^<]+)<', html)
print('page licence field:', lic)
j = json.loads(get(PAGE + '/download_url', {'csrf_token': csrf}, xhr=True))
dl = j['url']
print('download page reached')
dhtml = get(dl).decode('utf-8', 'ignore')
key = dl.rstrip('/').split('/')[-1]
ups = re.findall(r'data-upload_id="(\d+)".{0,800}?class="name"[^>]*>([^<]+)<', dhtml, re.S)
if not ups:
    ups = [(m.group(1), m.group(2)) for m in re.finditer(r'upload_id[^0-9]{0,6}(\d+).{0,600}?title="([^"]+\.zip)"', dhtml, re.S)]
print('uploads:', ups)
std = [u for u in ups if 'Standard' in u[1]]
if not std:
    sys.exit('no Standard upload found')
uid, name = std[0]
csrf2 = re.search(r'name="csrf_token" value="([^"]+)"', dhtml)
tok = csrf2.group(1) if csrf2 else csrf
raw = get(PAGE + '/file/%s?source=game_download&key=%s' % (uid, key), {'csrf_token': tok}, xhr=True)
j = json.loads(raw)
if 'url' not in j:
    print('file endpoint answered keys', list(j.keys()), str(j)[:300])
    raw = get(PAGE + '/file/%s?source=game_download&key=%s&after_download_lightbox=true' % (uid, key), {'csrf_token': csrf}, xhr=True)
    j = json.loads(raw); print('second try keys', list(j.keys()), str(j)[:300])
url = j['url']
dest = os.path.join(out, 'kit.zip')
with op.open(url, timeout=600) as r, open(dest, 'wb') as f:
    while True:
        b = r.read(1 << 20)
        if not b: break
        f.write(b)
print('saved', name, os.path.getsize(dest), 'bytes')
