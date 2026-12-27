"""Nutrition estimates per 100 g from a built-in Dutch/English table.

Estimates only. Unknown ingredients are reported, never guessed: a recipe
whose known grams cover less than half the total gets no headline value.
"""
import re

# key -> (kcal, protein g, carbs g, fat g, fiber g, density g/ml, grams per piece)
TABLE = {
    'kipfilet': (165, 31, 0, 3.6, 0, 1.05, 120), 'kip': (203, 20, 0, 13, 0, 1.05, 120),
    'chicken': (165, 31, 0, 3.6, 0, 1.05, 120), 'rundvlees': (250, 26, 0, 15, 0, 1.05, 120),
    'beef': (250, 26, 0, 15, 0, 1.05, 120), 'gehakt': (242, 17, 0, 19, 0, 1.05, None),
    'varkensvlees': (242, 17, 0, 19, 0, 1.05, 120), 'pork': (242, 17, 0, 19, 0, 1.05, 120),
    'zalm': (208, 20, 0, 13, 0, 1.05, 100), 'salmon': (208, 20, 0, 13, 0, 1.05, 100),
    'tonijn': (184, 26, 0, 9, 0, 1.05, 100), 'tuna': (184, 26, 0, 9, 0, 1.05, 100),
    'garnalen': (99, 24, 0, 0.3, 0, 1.0, 12), 'shrimp': (99, 24, 0, 0.3, 0, 1.0, 12),
    'ei': (155, 13, 1.1, 11, 0, 1.03, 50), 'egg': (155, 13, 1.1, 11, 0, 1.03, 50),
    'eieren': (155, 13, 1.1, 11, 0, 1.03, 50),
    'bloem': (364, 10.3, 76, 1, 2.7, 0.6, None), 'wheat flour': (364, 10.3, 76, 1, 2.7, 0.6, None),
    'rijst': (130, 2.7, 28, 0.3, 0.4, 0.85, None), 'rice': (130, 2.7, 28, 0.3, 0.4, 0.85, None),
    'pasta': (371, 13, 75, 1.5, 2.8, 0.7, None), 'noedels': (357, 12, 74, 1.9, 1.9, 0.7, None),
    'aardappel': (77, 2, 17, 0.1, 2.1, 1.0, 120), 'potato': (77, 2, 17, 0.1, 2.1, 1.0, 120),
    'ui': (40, 1.1, 9, 0.1, 1.7, 1.0, 110), 'onion': (40, 1.1, 9, 0.1, 1.7, 1.0, 110),
    'tomaat': (18, 0.9, 3.9, 0.2, 1.2, 1.0, 120), 'tomato': (18, 0.9, 3.9, 0.2, 1.2, 1.0, 120),
    'paprika': (31, 1.3, 6, 0.3, 1.7, 1.0, 120), 'pepper': (31, 1.3, 6, 0.3, 1.7, 1.0, 120),
    'wortel': (41, 0.9, 9.6, 0.2, 2.8, 1.0, 100), 'carrot': (41, 0.9, 9.6, 0.2, 2.8, 1.0, 100),
    'broccoli': (34, 2.8, 6.6, 0.4, 2.6, 1.0, 100), 'avocado': (160, 2, 8.5, 15, 6.7, 1.0, 150),
    'komkommer': (15, 0.7, 3.6, 0.1, 1.4, 1.0, 150), 'cucumber': (15, 1.4, 3.6, 0.1, 1.4, 1.0, 150),
    'sla': (15, 1.4, 2.9, 0.2, 1.3, 0.3, 60), 'lettuce': (15, 1.4, 2.9, 0.2, 1.3, 0.3, 60),
    'paddestoel': (22, 3.1, 3.3, 0.3, 2.3, 1.0, 30), 'mushroom': (22, 3.1, 3.3, 0.3, 2.3, 1.0, 30),
    'prei': (61, 2.1, 14.1, 0.3, 2.6, 1.0, 150), 'leek': (61, 2.1, 14.1, 0.3, 2.6, 1.0, 150),
    'bieslook': (30, 3.3, 4.4, 0.4, 3.1, 0.3, 10), 'chives': (30, 3.3, 4.4, 0.4, 3.1, 0.3, 10),
    'peterselie': (36, 3, 6.3, 0.8, 3.3, 0.3, 20), 'parsley': (36, 3, 6.3, 0.8, 3.3, 0.3, 20),
    'gember': (80, 1.8, 17.8, 0.8, 2, 1.0, 10), 'ginger': (80, 1.8, 17.8, 0.8, 2, 1.0, 10),
    'knoflook': (149, 6.4, 33, 0.5, 2.1, 1.0, 5), 'garlic': (149, 6.4, 33, 0.5, 2.1, 1.0, 5),
    'citroen': (29, 1.1, 9.3, 0.3, 2.9, 1.05, 80), 'lemon': (29, 1.1, 9.3, 0.3, 2.9, 1.05, 80),
    'bananen': (89, 1.1, 23, 0.3, 2.6, 1.0, 120), 'banana': (89, 1.1, 23, 0.3, 2.6, 1.0, 120),
    'appel': (52, 0.3, 14, 0.2, 2.4, 1.0, 150), 'apple': (52, 0.3, 14, 0.2, 2.4, 1.0, 150),
    'melk': (64, 3.4, 4.8, 3.3, 0, 1.03, None), 'milk': (64, 3.4, 4.8, 3.3, 0, 1.03, None),
    'boter': (717, 0.9, 0.1, 81, 0, 0.96, None), 'butter': (717, 0.9, 0.1, 81, 0, 0.96, None),
    'kaas': (402, 25, 0.4, 33, 0, 1.05, None), 'cheese': (402, 25, 0.4, 33, 0, 1.05, None),
    'room': (340, 2, 3.4, 36, 0, 1.0, None), 'cream': (340, 2, 3.4, 36, 0, 1.0, None),
    'yoghurt': (64, 3.5, 5, 2, 0, 1.05, None), 'kwark': (92, 12, 4.5, 0.5, 0, 1.05, None),
    'olijfolie': (884, 0, 0, 100, 0, 0.92, None), 'olie': (884, 0, 0, 100, 0, 0.92, None),
    'suiker': (387, 0, 100, 0, 0, 0.85, None), 'sugar': (387, 0, 100, 0, 0, 0.85, None),
    'honing': (304, 0.3, 82, 0, 0.2, 1.4, None), 'honey': (304, 0.3, 82, 0, 0.2, 1.4, None),
    'tomaatpuree': (86, 4.5, 16.5, 0.6, 3.2, 1.05, None), 'tomato paste': (86, 4.5, 16.5, 0.6, 3.2, 1.05, None),
    'bouillon': (12, 0.6, 1.8, 0.2, 0, 1.0, None), 'broth': (12, 0.6, 1.8, 0.2, 0, 1.0, None),
    'azijn': (20, 0, 0.6, 0, 0, 1.05, None), 'vinegar': (20, 0, 0.6, 0, 0, 1.05, None),
    'sojasaus': (60, 6.3, 6.6, 1, 0, 1.2, None), 'soy sauce': (60, 6.3, 6.6, 1, 0, 1.2, None),
    'tahin': (644, 14, 11, 53, 5.5, 0.9, None), 'tahini': (644, 14, 11, 53, 5.5, 0.9, None),
    'pindakaas': (588, 25, 20, 48, 6, 1.0, None), 'peanut butter': (588, 25, 20, 48, 6, 1.0, None),
    'bonen': (127, 8.7, 22.8, 0.5, 6.4, 1.0, None), 'beans': (127, 8.7, 22.8, 0.5, 6.4, 1.0, None),
    'rijstnoedels': (357, 12, 74, 1.9, 1.9, 0.7, None), 'noodles': (357, 12, 74, 1.9, 1.9, 0.7, 0.7, None),
    'havermout': (389, 13.5, 66, 7, 10, 0.5, None), 'oats': (389, 13.5, 66, 7, 10, 0.5, None),
    'sesam': (573, 19, 23, 50, 12, 0.7, None), 'sesame': (573, 19, 23, 50, 12, 0.7, None),
    'walnoten': (654, 15, 14, 65, 6.7, 0.6, None), 'walnut': (654, 15, 14, 65, 6.7, 0.6, None),
    'chocolade': (546, 4.9, 47, 31, 5, 1.2, None), 'chocolate': (546, 4.9, 47, 31, 5, 1.2, None),
    'koffie': (2, 0.1, 0, 0.03, 0, 1.0, None), 'thee': (1, 0.1, 0, 0, 0, 1.0, None),
    'water': (0, 0, 0, 0, 0, 1.0, None),
}
# Fix accidental 8-tuple above: keep table values 7-tuples.
TABLE['rijstnoedels'] = (357, 12, 74, 1.9, 1.9, 0.7, None)
_KEYS = sorted(TABLE, key=len, reverse=True)


def _lookup(name):
    text = ' ' + re.sub(r'[^a-zà-ÿ]+', ' ', name.casefold()) + ' '
    for key in _KEYS:
        if ' ' + key + ' ' in text or key in ('ei',) and re.search(r'\bei\b', text):
            return TABLE[key]
    return None


def grams_for(item):
    """Grams for one stored ingredient, or None when the amount is unknown."""
    qty, unit, entry = item.get('qty'), str(item.get('unit') or ''), _lookup(item.get('name') or '')
    if qty is None:
        return None
    qty = float(qty)
    if unit == 'g':
        return qty
    if unit == 'kg':
        return qty * 1000
    density = entry[5] if entry else 1.0
    if unit == 'ml':
        return qty * density
    if unit == 'l':
        return qty * 1000 * density
    if unit == 'tsp':
        return item.get('grams') or qty * 4.93 * density
    if unit == 'tbsp':
        return item.get('grams') or qty * 14.79 * density
    if unit == 'cup':
        return qty * 236.588 * density
    if unit == 'oz':
        return qty * 28.3495
    if unit == 'lb':
        return qty * 453.592
    if unit == 'fl oz':
        return qty * 29.5735 * density
    if unit == '' and entry and entry[6]:
        return qty * entry[6]
    return None


def estimate(recipe):
    """Per-serving nutrition for a legacy()-shaped recipe, or None if too sparse."""
    servings = max(1, int(recipe.get('servings') or 1))
    totals = [0.0] * 5
    known = unknown = 0.0
    unknown_names = []
    for item in recipe.get('ingredients', []):
        grams = grams_for(item)
        if grams is None:
            unknown_names.append(item.get('name', ''))
            continue
        entry = _lookup(item.get('name') or '')
        if entry is None:
            unknown += grams
            unknown_names.append(item.get('name', ''))
            continue
        known += grams
        for j in range(5):
            totals[j] += grams / 100 * entry[j]
    if known + unknown <= 0 or known / (known + unknown) < 0.5:
        return None
    per = [round(t / servings, 1) for t in totals]
    return dict(kcal=int(round(per[0])), protein=per[1], carbs=per[2], fat=per[3], fiber=per[4],
                perServing=True, servings=servings, covered=round(known / (known + unknown), 2),
                unknown=sorted(set(n for n in unknown_names if n))[:5], estimated=True)
