import re, math
from decimal import Decimal, ROUND_HALF_UP

# Approximate grams per US cup for loosely filled, chopped ingredients.
CUPS={'bieslook':48,'chives':48,'prei':89,'leeks?':89,'peterselie':60,'parsley':60,
      'koriander':16,'cilantro':16,'basilicum':24,'basil':24,'spinazie':30,'spinach':30,
      'bosui(?:tjes?)?':100,'lente-ui(?:en|tjes?)?':100,'uien?':150,'bloem':125,'flour':125,'suiker':200,
      'havermout':90,'paneermeel':110,'champignons':70,'walnoten':115,'pinda’s':145}
FACTORS={'cup':(236.588,'ml'),'oz':(28.3495,'g'),'lb':(453.592,'g'),'fl oz':(29.5735,'ml')}
def practical(q):
    step=0.1 if q<5 else 0.5 if q<10 else 1 if q<40 else 5 if q<150 else 10 if q<500 else 25
    rounded=float((Decimal(str(q))/Decimal(str(step))).quantize(1,rounding=ROUND_HALF_UP)*Decimal(str(step)))
    return rounded if rounded>0 and abs(q-rounded)<=q*.065 else round(q,3) or q

def metric(i):
    i=dict(i)
    u=str(i.get('unit') or '').strip().lower()
    u={'cups':'cup','lbs':'lb','tl':'tsp','el':'tbsp'}.get(u,u)
    q=i.get('qty')
    if q is None: return i
    q=float(q)
    if not math.isfinite(q) or q<=0: raise ValueError('Controleer de hoeveelheid.')
    name=i['name'].lower().split('(')[0]
    converted=u in FACTORS
    if converted:
        factor,u=FACTORS[u]
        q*=factor
    if u in ('ml','l') and not re.search(r'olie|sap|saus|bouillon|extract|azijn|siroop|melk|puree|soep|water|gedroogd|poeder',name):
        for herb,weight in CUPS.items():
            if re.search(r'\b(?:'+herb+r')\b',name):
                q=q*(1000 if u=='l' else 1)*weight/236.588
                u='g'
                converted=True
                i['estimate']=True
                break
    if u=='kg' and q<2:u,q='g',q*1000
    if u=='l' and q<2:u,q='ml',q*1000
    if u in ('ml','l') and not re.search(r'olie|sap|saus|bouillon|extract|azijn|siroop|melk|puree|soep|water',name):
        # Solids accidentally measured in volume: express as grams instead of ml.
        u,q='g',q*(1000 if u=='l' else 1)
        converted=True
        i['estimate']=True
    if u in ('g','ml') and (converted or not q.is_integer()):
        if not re.match(r'\s*(zout|gist|agar|bakpoeder|gelatine|zuiveringszout|pectine|baking soda)\b',name,re.I):
            q=practical(q)
        else: q=round(q,3) or q
    elif u in ('kg','l'):
        q=round(q,2)
    return dict(i,qty=q,unit=u)

def clean_name(i):
    """Move a leading amount/unit embedded in an ingredient name into qty/unit."""
    name=str(i.get('name') or '')
    m=re.match(r'^\s*(\d+(?:[.,]\d+)?)\s*(fl oz|tablespoons?|teaspoons?|eetlepels?|theelepels?|grammen?|gr|kg|ml|liter|l|tl|el|g|cups?|oz|lb)\.?\s+(\S.*\S|\S)\s*$',name,re.I)
    if m:
        unit={'gr':'g','gram':'g','grammen':'g','kg':'kg','ml':'ml','liter':'l','l':'l','tl':'tsp','el':'tbsp','eetlepel':'tbsp','eetlepels':'tbsp','theelepel':'tsp','theelepels':'tsp','tablespoon':'tbsp','tablespoons':'tbsp','teaspoon':'tsp','teaspoons':'tsp','cup':'cup','cups':'cup','oz':'oz','lb':'lb','fl oz':'fl oz'}[m.group(2).casefold()]
        if not i.get('unit'):
            i=dict(i,qty=float(m.group(1).replace(',','.')),unit=unit,name=m.group(3))
            return i
        return dict(i,name=m.group(3))
    units={'gr':'g','gram':'g','grammen':'g','kg':'kg','ml':'ml','liter':'l','l':'l','tl':'tsp','el':'tbsp','eetlepel':'tbsp','eetlepels':'tbsp','theelepel':'tsp','theelepels':'tsp','tablespoon':'tbsp','tablespoons':'tbsp','teaspoon':'tsp','teaspoons':'tsp','cup':'cup','cups':'cup','oz':'oz','lb':'lb','fl oz':'fl oz'}
    m=re.match(r'^\s*(fl oz|tablespoons?|teaspoons?|eetlepels?|theelepels?|grammen?|gr|kg|ml|liter|l|tl|el|g)\.?\s+(\S.*\S|\S)\s*$',name,re.I)
    if m:return dict(i,unit=i.get('unit') or units[m.group(1).casefold()],name=m.group(2))
    m=re.match(r'^\s*\d+\s+(\S.*\S|\S)\s*$',name)
    return dict(i,name=m.group(1)) if m else dict(i)

def _duration(step):
    total=0
    for n,unit in re.findall(r'(\d+(?:[.,]\d+)?)\s*((?:uur|uren|minuten?|min))\b',step,re.I):
        total+=float(n.replace(',','.'))*(60 if unit.casefold().startswith('uur') else 1)
    return total

def _kind(step,first=False):
    s=step.casefold()
    if first and re.search(r'\b(wek\w*|marineer|maak (de|het) (marinade|saus)|meng (de|het) marinade|zet .*te weken)\b',s):return 'early'
    if re.search(r'\b(wek\w*|mariner\w*|koel|rusten|opnemen|trekken|over nacht|overnacht|in de koelkast|op kamertemperatuur)\b',s):return 'wait'
    if re.search(r'\b(serveer|garneer|maak af|bestrijk|strooi|schep op|geef erbij|presenteer)\b',s):return 'finish'
    if re.search(r'\b(snijd|hak|rasp|schil|was|snipper|klop|kneed|bestuif|meng|maak (de|het) (deeg|beslag)|maak een)\b',s):return 'prep'
    return 'cook'

def split_phases(r):
    """Split a single lumped phase into staged phases, keeping step text and order."""
    phases=r.get('phases') or []
    if len(phases)!=1 or len(phases[0].get('steps',[]))<3:return r
    defaults={'early':5,'prep':10,'cook':20,'wait':30,'finish':5}
    grouped=[]
    for n,step in enumerate(phases[0]['steps']):
        kind=_kind(step,first=n==0)
        if grouped and grouped[-1]['kind']==kind:grouped[-1]['steps'].append(step)
        else:grouped.append(block(kind,0,step))
    for ph in grouped:
        ph['minutes']=max(1,round(sum(_duration(s) for s in ph['steps'])) or defaults[ph['kind']])
    return dict(r,phases=grouped)

def water(name):
    name=name.lower().strip().split('(')[0].split(',')[0].strip()
    return bool(re.fullmatch(r'(?:(?:heet|koud|warm|kokend|lauw|lauwwarm|gefilterd|ijskoud|vers|gekookt|boiling|cold|hot|warm|tap) )*(?:kraan|kook|ijs|leiding|drink)?water',name))

def pantry(name):
    name=name.lower().split('(')[0]
    if re.search(r'\b(verse?|bosje|takjes?|tenen?|teentjes?)\b',name): return False
    return bool(re.search(r'\b(?:\w*(?:saus|olie|azijn|zout|poeder|pasta van chili)|sauces?|oil|vinegar|salt|pepper|spices?|komijn|kaneel|sumak|kurkuma|paprikapoeder|steranijs|kardemom|kruidnagels?|laurier(?:blad)?|nootmuskaat|oregano|za.atar|zwarte peper|witte peper|gemalen peper|peper|chilivlokken|chilivlokkenmix|kerrie|kardemompeulen|kruidnagel|korianderzaad|venkelzaad|cayennepeper|saffraan|mosterdzaad|gedroogde kruiden|paprikapoeder|uienpoeder|knoflookpoeder|vadouvan|ras el hanout|garam masala|currypasta|bouillonpoeder|tamarindepasta|vissaus|tabasco|mayonaise|pesto|five spice|tahin[i]?|mosterd|ketjap|sambal|harissa|miso|gochujang|sriracha|mayonaise|ketchup|honing|suiker|rijstwijn|mirin|bouillonblokjes?)\b',name) and not re.search(r'\b(rode|groene|gele|spaanse) peper',name))

def block(kind,minutes,*steps):
    return dict(kind=kind,minutes=minutes,steps=list(steps))

def legacy(r):
    # Read-only presentation for recipes saved before timelines were introduced.
    if r.get('phases'): return r
    s=r['steps']
    r['ingredients']=[metric(i) for i in r['ingredients']]
    if len(s)==9 and 'shiitake' in s[0].lower() and '2 uur' in s[0] and 'weekvocht' in s[0] and r['minutes']==170:
        r['phases']=[block('early',3,'Spoel de gedroogde shiitake af en zet ze in heet water.'),
            block('wait',120,'Laat de shiitake minimaal 2 uur weken. Je kunt dit ook de avond ervoor doen.'),
            block('prep',7,'Knijp de shiitake uit. Bewaar het weekvocht en snijd de paddenstoelen in stukjes van ongeveer 6 mm.',
            'Snijd de prei en de bieslook fijn en hak de gember. Zet de sauzen en specerijen klaar.'),
            block('cook',38,*s[1:-1]),block('finish',2,s[-1])]
    elif r['art']=='aubergine' and len(s)==4 and r['minutes']==40:
        r['phases']=[block('prep',6,s[0]),block('cook',32,s[1],'Maak tijdens het roosteren de saus. '+s[2]),block('finish',2,s[3])]
    elif r['art']=='udon' and len(s)==3 and r['minutes']==15:
        r['phases']=[block('prep',7,s[0]),block('cook',6,s[1]),block('finish',2,s[2])]
    elif r['art']=='komkommer' and len(s)==3 and r['minutes']==10:
        r['phases']=[block('prep',7,*s[:2]),block('finish',3,s[2])]
    else:
        r['phases']=[block('cook',r['minutes'],*s)]
        r['unplanned']=True
    r['estimated']=True
    return r

def shopping_view(item):
    # Preserve the stored text until the user accepts a replacement.
    d=dict(item)
    text=d['label']
    parts=re.match(r'^(\d+(?:[.,]\d+)?)\s+(ml|g|l|kg)\s+(.+)$',text)
    d['water']=bool(parts and water(parts[3]))
    if parts and (',' in parts[1] or '.' in parts[1]):
        out=metric(dict(qty=parts[1].replace(',','.'),unit=parts[2],name=parts[3]))
        d['label']=f"{out['qty']:g} {out['unit']}".replace('.',',')+' '+parts[3]
    return d

def order_phases(r):
    phases=r.get('phases',[])
    for j in range(len(phases)-1):
        ph=phases[j]
        if ph['kind']=='prep' and phases[j+1]['kind']=='wait' and ph['steps'] and re.match(r'^(week |laat .*weken|marineer |zet .*weken)',ph['steps'][0],re.I):
            ph['kind']='early'
            if len(ph['steps'])>1 and ph['minutes']>1:
                phases.insert(j+2,block('prep',ph['minutes']-1,*ph['steps'][1:]))
                ph['steps']=ph['steps'][:1]
                ph['minutes']=1
            break
