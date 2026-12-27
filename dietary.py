"""Heuristic dietary classification from ingredient names.

Always flagged as an estimate: names are matched, recipes are not analysed.
"""
import re

def _has(names, pattern):
    return any(re.search(pattern, n, re.I) for n in names)

MEAT = r'\b(kip|kipfilet|kippen|rundvlees|runder|varkens|pork|beef|chicken|lam|lam|vis|zalm|salmon|tonijn|tuna|garnalen|shrimp|gehakt|steak|eend|duck|spek|bacon|worst|sausage|ham|kalkoen|turkey|mossel|oester|scampi|filet|bout|dij)\b'
# Avoid matching 'filet'/'dij' alone for fishless contexts is acceptable: heuristic.
DAIRY = r'\b(melk|milk|boter|butter|kaas|cheese|room|cream|yoghurt|kwark|panna cotta|mascarpone|ricotta|parmezaan|parmesan|mozzarella)\b'
EGG = r'\b(ei|eieren|egg|eggs)\b'
GLUTEN = r'\b(bloem|meel|tarwe|brood|pasta|couscous|paneermeel|wheat|flour|bread|sojasaus|soy sauce|udon|spaghetti|penne|tarwebloem)\b'
SPICY = r'\b(chili|chilivlokken|gochugaru|gochujang|sambal|harissa|sriracha|tabasco|cayenne|jalape|habanero|pittig|spicy|pepervlokken)\b'


def classify(recipe):
    names = [str(i.get('name', '')) for i in recipe.get('ingredients', [])]
    meat = _has(names, MEAT)
    dairy = _has(names, DAIRY)
    return dict(
        vegetarian=not meat,
        vegan=not meat and not dairy and not _has(names, EGG) and not _has(names, r'\b(honing|gelatine)\b'),
        glutenFree=not _has(names, GLUTEN),
        lactoseFree=not dairy,
        spicy=_has(names, SPICY),
        estimated=True,
    )
