"""Plan plain side rice as a parallel cooker task, leaving the main timeline editable."""
import re
from kitchen import block

PROMPT="""
Household preference: for rice served separately alongside or under a dish, use 'zilvervliesrijst (ongekookt)' and a rice cooker. Preserve the dry quantity. If only cooked rice or no quantity is given, estimate 75 g dry per serving and mark this in notes. Do not list water for the cooker; retain any water used for other tasks.
For each source step that only cooks this side rice, output the exact step text [RIJSTKOKER]. When a source step also contains other actions, keep all those actions and their timings and use [RIJSTKOKER] as a separate step string. The application adds a single parallel 45–50 minute cooker task automatically. Do not include those minutes in other phases. Preserve instructions to serve the rice.
Do not apply this preference to rice cooked in the dish (e.g. risotto, paella, pilaf, rice pudding), leftover or fried rice, sushi, or rice-derived products such as noodles, wine and vinegar.
"""

RICE=re.compile(r'\b(?:(?:(?:witte?|bruine?|jasm(?:ij|i|y)ne?|basmati|pandan|langkorrel|zilvervlies|white|brown|jasmine)\s*[- ]?)*(?:rijst|rice)|basmati)\b',re.I)
SPECIAL=re.compile(r'risotto|paella|pilaf|pilav|biryani|sushi|congee|rijstpap|rijstpudding|kleefrijst|gebakken rijst|fried rice|nasi goreng|eenpansrijst|one.pot rice',re.I)
SERVE=re.compile(r'\b(?:serveer|geef|schep|verdeel|serve)\b[^.]{0,130}\b(?:op|met|over|naast|with|on|over a bed of)\s+(?:(?:de|wat|gestoomde|gekookte|steamed|hot)\s+)*(?:(?:witte|bruine|jasmijn|pandan|basmati|zilvervlies)\s*)?(?:rijst|rice)\b',re.I)
NAME='zilvervliesrijst (ongekookt)'
MARK='[RIJSTKOKER]'

def is_rice(name):
    return bool(RICE.search(name) and not re.search(r'water|azijn|vinegar|wijn|wine|olie|oil|noedel|noodle|meel|flour|papier|paper|cake|melk|milk|siroop|syrup|cracker|paste|pasta|restje|leftover|afgekoeld',name,re.I))

def schedule(phases):
    total=sum(p['minutes'] for p in phases)
    finish=0
    for p in reversed(phases):
        if p['kind']!='finish':break
        finish+=p['minutes']
    before=50+finish
    return dict(minutes=50,start=max(0,total-before),headStart=max(0,before-total),
                step='Doe de zilvervliesrijst in de rijstkoker. Voeg water toe volgens de markering of handleiding voor zilvervliesrijst. Start het programma voor zilvervliesrijst (45–50 minuten).')

def prepare(r):
    """Only invoked for AI drafts and deliberate conversions, never on a regular edit."""
    phases=r['phases']
    ingredients=r['ingredients']
    text=' '.join(s for p in phases for s in p['steps'])
    if SPECIAL.search(r['title']) or re.search(r'\b(?:eenpans|one.pot)\w*.*(?:rijst|rice)',r['title'],re.I) or any(SPECIAL.search(i['name']) for i in ingredients):return
    matches=[i for i in ingredients if is_rice(i['name'])]
    if not matches and not SERVE.search(text) and MARK not in text and not re.search(r'\bmet (?:witte |bruine )?rijst\b',r['title'],re.I):return
    if len(matches)>1:return
    if re.search(r'\b(?:voeg|roer|bak|fruit|schep)\b[^.]{0,30}\brijst\b[^.]{0,45}\b(?:bouillon|saus|wok|mee|glazig|door het mengsel)\b',text,re.I) and MARK not in text:return
    if matches:
        item=matches[0]
    else:
        item=dict(name=NAME,qty=None)
        ingredients.append(item)
    if not item.get('qty') or not item.get('unit') or re.search(r'\b(?:gekookte?|gestoomde?|cooked|steamed)\b',item['name'],re.I):
        item.update(qty=int(r['servings'])*75,unit='g',grams=None,estimate=True)
    item['name']=NAME
    r['ingredients']=[i for i in ingredients if not re.fullmatch(r'water (?:voor (?:de )?|for (?:the )?)(?:\w+ )?(?:rijst|rice)|rijstwater',i['name'],re.I)]
    revised=clean_method(phases)
    rice_water=any(RICE.search(s) and re.search(r'\bwater\b',s,re.I) for p in phases for s in p['steps'])
    if rice_water and not any(re.search(r'\bwater\b',s,re.I) for p in revised for s in p['steps']):
        r['ingredients']=[i for i in r['ingredients'] if i['name'].lower()!='water']
    if not revised:revised=[block('finish',1,'Maak de zilvervliesrijst los en serveer.')]
    r.update(phases=revised,riceCooker=True)

def clean_method(phases):
    """Keep non-rice sentences even when the source combined several tasks."""
    revised=[]
    rice_context=False
    for p in phases:
        kept=[]
        for step in p['steps']:
            sentences=[]
            for s in re.split(r'(?<=[.!?])\s+',step):
                s=s.strip()
                if s==MARK:
                    rice_context=True
                    continue
                s=s.replace(MARK,'').strip()
                if not s:continue
                direct=RICE.search(s) or 'rijstkoker' in s.lower()
                action=re.match(r'(?:intussen[:,]? |ondertussen[:,]? )?(?:breng|doe|kook|bereid|spoel|was|stoom|giet|laat|zet|start|voeg|dek|neem|haal|verlaag|cook|rinse|simmer|boil)\b',s,re.I)
                continuation=rice_context and re.search(r'deksel|vuur|rusten|nagaren|droogkoken|giet af|stomen',s,re.I)
                mixed=re.search(r'\b(?:kip\w*|saus|currypasta|vlees|vis|groente\w*|tofu|bouillon|serveer|bak|snijd|fruit|frituur|meng|wok|roerbak|stoof|verdeel|garn\w*|eieren)\b',s,re.I)
                if action and (direct or continuation) and not mixed:
                    rice_context=True
                    continue
                rice_context=False
                sentences.append(RICE.sub('zilvervliesrijst',s))
            if sentences:kept.append(' '.join(sentences))
        if kept:revised.append(block(p['kind'],p['minutes'],*kept))
    return revised
