"""Local lookup against the reusable Checkjebon catalogue. Prices in cents."""
import urllib.parse, json, math, os, re, threading, time, unicodedata, urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import datetime, timezone

SHOPS={'ah':'https://www.ah.nl/producten/product/','jumbo':'https://www.jumbo.com/producten/','plus':'https://www.plus.nl/product/'}
SOURCE='https://www.checkjebon.nl/data/supermarkets.json'
CACHE=Path(os.getenv('DATA','data'))/'supermarkets.json'
_lock=threading.Lock()
_current=None
_retry=0

def norm(s):
    return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()))

def build(blob):
    shops={}
    for store in blob['stores']:
        code=store['n']
        if code not in SHOPS:continue
        rows={}
        for p in store['d']:
            link=p.get('l','')
            if not link or not p.get('p') or p['p']<=0 or not p.get('n') or '..' in link:continue
            if code=='ah' and not re.fullmatch('wi[0-9]+/[^/]+',link):continue
            name=p['n']
            size=p.get('s') or ''
            if not size:
                m=re.search(r'\b\d+(?:[.,]\d+)?\s*(?:stuks?|kg|g|l|ml)$',name,re.I)
                if m:size=m[0]
            text=norm(name)
            rows[link]=(dict(shop=code,sku=link,name=name,size=size,cents=round(p['p']*100),
                             url=SHOPS[code]+urllib.parse.quote(link,safe="/%-._~,")),text,set(text.split()))
        shops[code]=rows
    if len(shops.get('ah',{}))<1000: raise ValueError('Onvolledige productlijst.')
    return shops,blob['date']

def catalog():
    global _current,_retry
    with _lock:
        if _current is None and CACHE.exists():
            try:_current=build(json.loads(CACHE.read_bytes()))
            except (ValueError,TypeError,KeyError,OSError):pass
        try:
            fresh=_current is not None and time.time()-CACHE.stat().st_mtime<86400
        except FileNotFoundError:
            fresh=False
        if fresh:return (*_current,False)
        if time.time()>=_retry:
            try:
                with urllib.request.urlopen(SOURCE,timeout=12) as res:
                    date=parsedate_to_datetime(res.headers['Last-Modified']).date().isoformat()
                    stores=[s for s in json.loads(res.read(25000000)) if s['n'] in SHOPS]
                blob=dict(date=date,stores=stores)
                loaded=build(blob)
                tmp=CACHE.with_suffix('.tmp')
                tmp.write_text(json.dumps(blob,ensure_ascii=False))
                tmp.replace(CACHE)
                _current=loaded
                return (*loaded,False)
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                _retry=time.time()+300
        if _current is None:raise ValueError('Prijzen niet bereikbaar. Probeer het later opnieuw.')
        return (*_current,True)

def convert(n,u):
    n=float(n.replace(',','.'))
    u=u.lower()
    if u in ('kg','kilo'):return n*1000,'g'
    if u in ('l','liter'):return n*1000,'ml'
    if u=='cl':return n*10,'ml'
    if u in ('gram','gr','g'):return n,'g'
    if u=='ml':return n,'ml'
    return n,'st'

def pack(size):
    text=re.sub(r'^(?:ca\.?|per)\s*','',size.lower().strip())
    if text in ('stuk','st','st.'):return 1,'st'
    m=re.fullmatch(r'(?:(\d+)\s*[x×]\s*)?(\d+(?:[.,]\d+)?)\s*(kg|g|gr|gram|l|ml|cl|liter|stuks?|st\.?)',text)
    if not m:return 0,''
    n,u=convert(m[2],m[3])
    return n*int(m[1] or 1),u

def ingredient(label):
    # Also accept pack counts from older lists, e.g. 2 × 225 g rulstukjes.
    multi=re.match(r'^\s*(\d+)\s*[×x]\s*(\d+(?:[.,]\d+)?)\s*(kg|g|l|ml|stuks?)\s+',label,re.I)
    if multi: label=str(int(multi[1])*float(multi[2].replace(',','.')))+' '+multi[3]+' '+label[multi.end():]
    m=re.match(r'^\s*(\d+(?:[.,]\d+)?)\s*(kg|gram|gr|g|l|liter|ml|cl|stuks?|st|el|tl|tbsp|tsp)?\b\s*',label,re.I)
    measures={}
    if m:
        label=label[m.end():]
        u=(m[2] or 'st').lower()
        if u in ('el','tl','tsp','tbsp'):
            measures['ml']=float(m[1].replace(',','.'))*(15 if u in ('el','tbsp') else 5)
            grams=re.match(r'\(\s*≈?\s*([\d.,]+) g\)',label)
            if grams:measures['g']=float(grams[1].replace(',','.'))
        else:
            q,unit=convert(m[1],u)
            measures[unit]=q
    label=re.sub(r'\(\s*≈?\s*[\d.,]+ g\)','',label).strip()
    if re.match(r'tee(?:n|ntje)s?\b|tenen\b',label) and 'knoflook' in label:
        measures={'st':math.ceil(measures.get('st',1)/8)}
    name=norm(label.split('(')[0].split(',')[0])
    name=re.sub(r'\b(?:ah|jumbo|plus|verse?|grof|fijn|gesneden|gehakt(?=e )|fijngesneden|fijngehakte?|gehakte|geraspte?|kleine?|grote?|middelgrote?|tenen|teentjes?|teen|optioneel|stukjes|naar smaak|biologische)\b',' ',name)
    name=' '.join(name.split())
    name=re.sub(r'\bshiitakes?(?: paddenstoelen)?\b','shiitake',name)
    aliases={'aubergines':'aubergine','courgettes':'courgette','citroenen':'citroen','komkommers':'komkommer','limoenen':'limoen','uien':'ui','eieren':'ei','tomaten':'tomaat','bosuitjes':'bosui','pistachenoten':'pistache','vega rulstukjes':'plantaardig rulgehakt','zonnebloem olie':'zonnebloemolie','olie':'zonnebloemolie','vijf kruidenpoeder':'five spice','zout':'zout'}
    if name=='zonnebloemolie' or name=='olie' and 'neutrale' in label:name='zonnebloemolie'
    elif name=='olie':return name,measures
    return aliases.get(name,name),measures

# Keep automatic choices conservative. Other products are offered for manual review.
equiv={'ei':{'ei','eieren','scharreleieren','uitloopeieren','scharrelei','uitloopei'},
 'zout':{'zout','zeezout','tafelzout','keukenzout','jodiumzout'},
 'pistache':{'pistachenoten','pistaches'},'tomaat':{'tomaten','tomaat'},'ui':{'ui','uien'},
 'bosui':{'bosui','bosuien','bosuitjes','saladeui','lenteui'},
 'komijn':{'komijn','komijnzaad'},'tahin':{'tahin','tahini'},'gedroogde':{'gedroogd','gedroogde'},
 'plantaardig':{'vega','vegan','plantaardig','plantaardige','vegetarisch','vegetarische'}}
extra=set('ah jumbo plus bio biologisch biologische voordeel voordeelverpakking grootverpakking klein groot vers verse witte naturel nature pure puur extra terra scharrel m l s xl rondeel vrije uitloop ongezouten gewassen gemalen mild traditioneel traditionale traditioneel vierge virgin glazen fles blikje blik pot zak pak verpakking gekookt gesneden fijngesneden middelgroot stuks stuk st g kg gram ml liter cl gepeld gepelde onbewerkt sesampasta euroma verstegen fairtrade fair trade originele original'.split())
def fit(words,terms,text):
    if not terms:return 0
    hits=[equiv.get(w,{w}) & words for w in terms]
    if not all(hits):return 0
    rest=words.difference(extra,*hits)
    rest={w for w in rest if not w.isdigit()}
    if 'zout' in terms and rest <= {'jozo','jodium','met','fijn','zakje'}:return 2
    if not rest:
        if 'gesneden' in words and 'gesneden' not in terms and 'ei' in terms:return 1
        if words.intersection({'bieslook','peterselie','koriander','basilicum','dille','munt'}) and words.intersection({'verstegen','euroma','pot'}):return 1
        return 2
    # Simple branded staples such as Kikkoman Sojasaus.
    if len(rest)==1 and text.split()[0] in rest and terms[-1] in {'sojasaus','olijfolie','zonnebloemolie','tahin','sumak','ketjap','sesamolie','oestersaus','rijstazijn','balsamico','mayonaise'}:return 2
    return 1

def priced(row,measures,date):
    size,unit=pack(row['size'])
    compatible=not measures or (size>0 and unit in measures)
    count=max(1,math.ceil(measures[unit]/size)) if compatible and measures else 1
    return dict(row,count=count,total=count*row['cents'],date=date,compatible=compatible)

def search(rows,label,date,query=None):
    original,measures=ingredient(label)
    name=norm(query) if query else original
    terms=name.split()
    hits=[]
    for row,text,words in rows.values():
        level=fit(words,terms,text)
        if not level and query and terms and all(any(w.startswith(t) for w in words) for t in terms):level=1
        if not level:continue
        item=priced(row,measures,date)
        item['auto']=level==2 and item['compatible'] and not query
        hits.append((not item['auto'],not item['compatible'],level!=2,len(words),item['total'],item['name'],item))
    hits.sort(key=lambda t:(t[0],t[1],t[2],t[4] if not t[0] else t[3],t[4],t[5]))
    choices=[h[-1] for h in hits]
    return dict(query=name,options=choices[:45],more=len(choices)>45)

def selection(db,item,original):
    product=item.get('product')
    if not product:
        db.execute('delete from matches where id=?',(item['id'],))
        return
    stores,date,_=catalog()
    entry=stores.get(product['shop'],{}).get(product['sku'])
    if not entry or date!=product['date']:
        raise ValueError('De catalogus is gewijzigd. Zoek opnieuw.')
    current=priced(entry[0],ingredient(original)[1],date)
    count=int(product['count'])
    if not 1<=count<=9999:raise ValueError('Controleer het aantal verpakkingen.')
    current.update(count=count,total=count*current['cents'])
    db.execute('insert or replace into matches values(?,?)',(item['id'],json.dumps(current)))

def show(db,member):
    from kitchen import shopping_view
    return [dict(shopping_view(dict(id=row['id'],label=row['label'],done=row['done'])),product=json.loads(row['body']) if row['body'] else None)
        for row in db.execute('select s.*,m.body from shopping s left join matches m on s.id=m.id where s.member=? order by s.id',(member,))]
