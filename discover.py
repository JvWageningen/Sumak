"""Public recipe search. Never follow untrusted links or send profile information."""
import json,re,html,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

sites={'www.lekkerensimpel.com':'Lekker en Simpel','www.recipetineats.com':'RecipeTin Eats','thewoksoflife.com':'The Woks of Life'}

def valid_source(url):
    if not isinstance(url,str) or not re.fullmatch(r'https://[a-z.]+/[a-zA-Z0-9_-]{1,240}/?',url):return None
    if urllib.parse.urlsplit(url).netloc in sites:return url

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Sumak/1.0 (personal recipe reader)','Accept':'text/html'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=10) as res:
        data=res.read(3500001)
        if len(data)>3500000:raise ValueError('Bronpagina is te groot.')
        return data.decode('utf-8','replace')

class Links(HTMLParser):
    def __init__(self,host):
        super().__init__()
        self.host=host
        self.found={}
        self.heading=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        cls=a.get('class') or ''
        if tag in ('h2','h3'):self.heading='wp-block-post-title' in cls
        if tag!='a' or not (self.heading or {'post-item__anchor','entry-title-link'} & set(cls.split())):return
        url=valid_source(a.get('href'))
        if url and url.startswith('https://'+self.host+'/'):
            title=url.rstrip('/').split('/')[-1].replace('-',' ').capitalize()
            self.found[url]=dict(url=url,title=title,site=sites[self.host])
    def handle_endtag(self,tag):
        if tag in ('h2','h3'):self.heading=False

def results(host,q):
    links=Links(host)
    try:links.feed(fetch('https://'+host+'/?'+urllib.parse.urlencode({'s':q})))
    except (OSError,ValueError):return None
    # Sites often append featured posts even to a page with no matches.
    keywords=[w for w in re.findall(r'[^\W_]+',q.casefold()) if len(w)>2 and w not in ('with','the','met','and','van','een','voor','recipe','recept')]
    def score(item):
        title=item['title'].casefold()
        return sum(w in title for w in keywords)
    ranked=sorted(links.found.values(),key=score,reverse=True)
    return [item for item in ranked if not keywords or score(item)][:5]

def search(nl,en):
    with ThreadPoolExecutor(max_workers=3) as pool:
        groups=list(pool.map(results,sites,[nl,en,en]))
    return dict(items=[group[i] for i in range(5) for group in groups if group and i<len(group)],
                unavailable=[sites[h] for h,g in zip(sites,groups) if g is None],terms=list(dict.fromkeys([nl,en])))

def nodes(x):
    if isinstance(x,list):
        for v in x:yield from nodes(v)
    elif isinstance(x,dict):
        yield x
        yield from nodes(x.get('@graph'))

def instructions(x):
    if isinstance(x,str):yield html.unescape(re.sub('<[^>]*>',' ',x))
    elif isinstance(x,list):
        for v in x:yield from instructions(v)
    elif isinstance(x,dict):
        yield from instructions(x.get('itemListElement') or x.get('text'))

def read(url):
    if not valid_source(url):raise ValueError('Onbekende receptbron.')
    try:page=fetch(url)
    except (OSError,ValueError):raise ValueError('Bron niet bereikbaar. Kies een ander resultaat of plak zelf de tekst.')
    for raw in re.findall(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>',page,re.I|re.S):
        try:obj=json.loads(raw)
        except ValueError:continue
        for r in nodes(obj):
            if 'Recipe' not in str(r.get('@type')):continue
            steps=list(instructions(r.get('recipeInstructions')))
            if steps and r.get('recipeIngredient'):
                data={k:r.get(k) for k in ('name','recipeYield','prepTime','cookTime','totalTime','recipeIngredient')}
                data['steps']=steps
                if len(json.dumps(data))<=40000:return data
    raise ValueError('Deze pagina bevat geen volledig leesbaar recept. Kies een ander resultaat of plak de tekst.')

def _public_host(url):
    """Reject non-HTTPS, localhost and private/link-local targets (SSRF guard)."""
    import ipaddress, socket
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.hostname == 'localhost':
        raise ValueError('Plak een geldige https:// recept-URL.')
    try:
        for _, _, _, _, sockaddr in socket.getaddrinfo(parts.hostname, 443, proto=socket.IPPROTO_TCP):
            if ipaddress.ip_address(sockaddr[0]).is_private or ipaddress.ip_address(sockaddr[0]).is_loopback or ipaddress.ip_address(sockaddr[0]).is_link_local:
                raise ValueError('Deze URL wijst naar een intern adres.')
    except ValueError:
        raise
    except OSError as e:
        raise ValueError('Host niet bereikbaar.') from e


def read_url(url):
    """Fetch any public https page and return its Schema.org Recipe, if present."""
    _public_host(url)
    try:
        page = fetch(url)
    except (OSError, ValueError) as e:
        raise ValueError('Bron niet bereikbaar. Kies een andere URL of plak zelf de tekst.') from e
    for raw in re.findall(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.I | re.S):
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        for r in nodes(obj):
            if 'Recipe' not in str(r.get('@type')):
                continue
            steps = list(instructions(r.get('recipeInstructions')))
            if steps and r.get('recipeIngredient'):
                data = {k: r.get(k) for k in ('name', 'recipeYield', 'recipeIngredient')}
                data['steps'] = steps
                if len(json.dumps(data)) <= 40000:
                    return data
    raise ValueError('Deze pagina bevat geen Schema.org-recept. Plak de recepttekst of gebruik Ontdek met AI.')


def publisher_photo(page):
    """Only take the published Recipe image, never ads, generated art or arbitrary URLs."""
    if not valid_source(page):return None
    host=urllib.parse.urlsplit(page).hostname
    data=fetch(page)
    for raw in re.findall(r'<script\b[^>]*application/ld\+json[^>]*>(.*?)</script>',data,re.I|re.S):
        try:obj=json.loads(raw)
        except ValueError:continue
        for r in nodes(obj):
            if 'Recipe' not in str(r.get('@type')):continue
            image=r.get('image')
            for entry in image if isinstance(image,list) else [image]:
                url=entry.get('url') if isinstance(entry,dict) else entry
                if not isinstance(url,str) or not re.fullmatch(r'https://'+re.escape(host)+r'/(?:wp-content/uploads|tachyon)/[a-zA-Z0-9_./%-]+\.jpe?g',url,re.I):continue
                if '..' in url or re.search('ai-generated|midjourney|dall-e',url,re.I):continue
                try:
                    req=urllib.request.Request(url,headers={'User-Agent':'Sumak/1.0 (personal recipe reader)','Referer':page,'Accept':'image/jpeg,image/webp'})
                    with urllib.request.build_opener(NoRedirect).open(req,timeout=7) as res:
                        photo=res.read(4500001)
                    if photo_type(photo) and len(photo)<=4500000:return photo
                except OSError:continue

translations={'kip':'chicken','kippenbout':'chicken','kippenbouten':'chicken','kipfilet':'chicken','kipdij':'chicken','kipdijfilet':'chicken','gojuchang':'gochujang','koreaanse':'korean','komkommer':'cucumber','aubergine':'eggplant','tahin':'tahini','sesam':'sesame','chiliolie':'chili','kaas':'cheese','pittige':'spicy','gehakt':'minced','ei':'egg','eieren':'eggs','rijst':'rice','noedels':'noodles','rundvlees':'beef','gember':'ginger','zalm':'salmon','garnalen':'shrimp','soep':'soup','taart':'cake','salade':'salad','knoflook':'garlic','tomaat':'tomato','citroen':'lemon','chocolade':'chocolate'}
def keywords(title):
    words=re.findall(r'[^\W_]+',title.casefold().split('(')[0])
    return [w for w in words if len(w)>=2 and w not in 'de het en een van met zonder op uit voor bij in the a and or with of saus oven'.split()]

def candidates(title):
    nl=keywords(title)[:4]
    if not nl:return []
    en=[translations.get(w,w) for w in nl]
    hits=search(' '.join(nl[:3]),' '.join(en[:3]))['items']
    if not hits and len(en)>1:hits=search(nl[0],en[0])['items']
    def score(hit):
        found=set(keywords(hit['title']))
        if 'fried' in found and 'oven' in title.casefold():return 0
        count=sum(bool({a,b}&found) for a,b in zip(nl,en))
        if count<min(2,len(nl)) or (len(nl)==1 and len(nl[0])<3):return 0
        return count/max(len(nl),len(found),1)
    return [x['url'] for x in sorted(hits,key=score,reverse=True) if score(x)>=0.28][:3]

def find_photo(title,source=None):
    if source:
        try:
            photo=publisher_photo(source)
            if photo:return photo,source
        except (OSError,ValueError):pass
    for url in candidates(title):
        if url==source:continue
        try:
            photo=publisher_photo(url)
            if photo:return photo,url
        except (OSError,ValueError):continue
    return None

def photo_type(photo):
    if photo.startswith(b'\xff\xd8\xff') and photo.endswith(b'\xff\xd9'):return 'image/jpeg'
    if photo.startswith(b'RIFF') and photo[8:12]==b'WEBP':return 'image/webp'
