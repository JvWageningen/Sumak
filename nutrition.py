"""Nutrition estimates per 100 g from a built-in Dutch/English table.

Estimates only. Ingredients missing from the table fall back to a
category profile (meat, dairy, grain, vegetable, ...) with a density and
per-piece default where applicable. Only ingredients that cannot be
weighed at all (no amount, no unit, no piece default) stay unknown: a
recipe whose weighed ingredients cover less than half the total gets no
headline value.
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
    # Extra common ingredients (per 100 g, density g/ml, grams per piece).
    'kippendij': (179, 19, 0, 11, 0, 1.05, 150), 'kalkoen': (165, 30, 0, 3.5, 0, 1.05, 120),
    'lamsvlees': (294, 25, 0, 21, 0, 1.05, 120), 'rundgehakt': (242, 17, 0, 19, 0, 1.05, None),
    'spek': (518, 9, 0, 52, 0, 0.95, None), 'bacon': (518, 9, 0, 52, 0, 0.95, None),
    'ham': (145, 20, 0, 6, 0, 1.05, None), 'worst': (250, 13, 1.5, 21, 0, 1.05, None),
    'kabeljauw': (82, 18, 0, 0.7, 0, 1.05, 150), 'cod': (82, 18, 0, 0.7, 0, 1.05, 150),
    'mozzarella': (280, 18, 1, 23, 0, 1.05, None), 'feta': (265, 17, 4, 21, 0, 1.05, None),
    'parmezaan': (431, 38, 0.6, 29, 0, 1.2, None), 'ricotta': (138, 11, 3, 9, 0, 1.05, None),
    'slagroom': (340, 2, 3.4, 36, 0, 1.0, None), 'creme fraiche': (192, 3, 2.4, 19, 0, 1.0, None),
    'boterham': (265, 9, 49, 3.5, 2.7, 0.3, 35), 'brood': (265, 9, 49, 3.5, 2.7, 0.3, 35),
    'bread': (265, 9, 49, 3.5, 2.7, 0.3, 35), 'wrap': (308, 9, 54, 6, 1.6, 0.5, 50),
    'tortilla': (308, 9, 54, 6, 1.6, 0.5, 50), 'paneermeel': (397, 13, 76, 1.5, 3.3, 0.5, None),
    'couscous': (371, 13, 75, 1.5, 2.8, 0.7, None), 'quinoa': (368, 14, 64, 6, 7, 0.8, None),
    'bulgur': (342, 12, 70, 1.4, 8, 0.8, None), 'gekookte rijst': (130, 2.7, 28, 0.3, 0.4, 1.0, None),
    'cooked rice': (130, 2.7, 28, 0.3, 0.4, 1.0, None),     'linzen': (116, 9, 20, 0.4, 7.9, 1.0, None), 'kikkererwten': (164, 9, 27, 6, 7.6, 1.0, None),
    'chickpea': (164, 9, 27, 6, 7.6, 1.0, None), 'mais': (96, 3.4, 21, 1.5, 2.7, 0.7, None),
    'corn': (96, 3.4, 21, 1.5, 2.7, 0.7, None), 'spinazie': (23, 2.9, 3.6, 0.4, 2.2, 0.3, 30),
    'spinach': (23, 2.9, 3.6, 0.4, 2.2, 0.3, 30), 'courgette': (17, 1.2, 3.1, 0.3, 1.1, 1.0, 200),
    'zucchini': (17, 1.2, 3.1, 0.3, 1.1, 1.0, 200), 'aubergine': (25, 1.3, 6, 0.2, 3.3, 1.0, 250),
    'eggplant': (25, 1.3, 6, 0.2, 3.3, 1.0, 250), 'pompoen': (26, 1, 6.5, 0.1, 2.8, 1.0, 200),
    'zoete aardappel': (86, 1.6, 20, 0.1, 2.8, 1.0, 150), 'sweet potato': (86, 1.6, 20, 0.1, 2.8, 1.0, 150),
    'selderij': (14, 0.7, 2.9, 0.2, 1.6, 1.0, 40), 'celery': (14, 0.7, 2.9, 0.2, 1.6, 1.0, 40),
    'kool': (25, 1.3, 5.8, 0.1, 2.6, 0.7, 200), 'cabbage': (25, 1.3, 5.8, 0.1, 2.6, 0.7, 200),
    'asperge': (20, 2.2, 3.4, 0.2, 2.1, 1.0, 30), 'asparagus': (20, 2.2, 3.4, 0.2, 2.1, 1.0, 30),
    'champignon': (22, 3.1, 3.3, 0.3, 2.3, 1.0, 30), 'limoen': (25, 1.1, 7.6, 0.2, 2.7, 1.05, 50),
    'lime': (25, 1.1, 7.6, 0.2, 2.7, 1.05, 50), 'sinaasappel': (47, 0.9, 9.4, 0.2, 2.4, 1.0, 130),
    'orange': (47, 0.9, 9.4, 0.2, 2.4, 1.0, 130), 'peer': (57, 0.4, 15, 0.2, 3.1, 1.0, 150),
    'pear': (57, 0.4, 15, 0.2, 3.1, 1.0, 150), 'aardbei': (32, 0.7, 7.7, 0.3, 2, 1.0, 15),
    'strawberry': (32, 0.7, 7.7, 0.3, 2, 1.0, 15), 'mango': (60, 0.8, 15, 0.4, 1.6, 1.0, 150),
    'ananas': (50, 0.5, 13, 0.1, 2.3, 1.0, 150), 'pineapple': (50, 0.5, 13, 0.1, 2.3, 1.0, 150),
    'rozijnen': (299, 3.1, 79, 0.5, 3.4, 0.7, None), 'raisin': (299, 3.1, 79, 0.5, 3.4, 0.7, None),
    'dadels': (282, 2.5, 76, 0, 8, 0.8, None), 'dates': (282, 2.5, 76, 0, 8, 0.8, None),
    'amandelen': (579, 21, 22, 50, 12, 0.6, None), 'almond': (579, 21, 22, 50, 12, 0.6, None),
    'hazelnoten': (628, 15, 17, 61, 9.7, 0.6, None), 'hazelnut': (628, 15, 17, 61, 9.7, 0.6, None),
    'pinda': (567, 26, 16, 49, 8.5, 0.7, None), 'peanut': (567, 26, 16, 49, 8.5, 0.7, None),
    'zonnebloemolie': (884, 0, 0, 100, 0, 0.92, None), 'koolzaadolie': (884, 0, 0, 100, 0, 0.92, None),
    'mayonaise': (702, 1.1, 0.6, 78, 0, 0.95, None), 'mayonnaise': (702, 1.1, 0.6, 78, 0, 0.95, None),
    'ketchup': (113, 1.2, 27, 0.1, 1.5, 1.05, None), 'mosterd': (120, 3.4, 6.4, 9.5, 4.4, 1.05, None),
    'mustard': (120, 3.4, 6.4, 9.5, 4.4, 1.05, None), 'gochujang': (110, 2, 20, 2, 2, 1.15, None),
    'sriracha': (60, 0.8, 9, 0.5, 0.5, 1.05, None), 'chiliolie': (700, 0, 0, 78, 0, 0.9, None),
    'sap': (45, 0.4, 11, 0, 0.1, 1.0, None), 'juice': (45, 0.4, 11, 0, 0.1, 1.0, None),
    'rijstazijn': (20, 0, 0.6, 0, 0, 1.05, None), 'granaatappel': (83, 1.2, 18.7, 0.7, 4.2, 1.0, None),
}
# Fix accidental 8-tuple above: keep table values 7-tuples.
TABLE['rijstnoedels'] = (357, 12, 74, 1.9, 1.9, 0.7, None)
_KEYS = sorted(TABLE, key=len, reverse=True)

# Category fallback: (keywords, nutrients per 100 g, density g/ml, grams per piece).
# Checked longest-keyword-first; first match wins. Pieces only for count units.
_FALLBACK = [
    (('zonnebloemolie', 'koolzaadolie', 'olijfolie', 'olie', 'oil', 'margarine', 'boter', 'butter'), (884, 0, 0, 100, 0), 0.92, None),
    (('suiker', 'sugar', 'honing', 'honey', 'siroop', 'syrup', 'ahorn', 'agave'), (390, 0, 100, 0, 0), 0.85, None),
    (('kaas', 'cheese', 'feta', 'mozzarella', 'parmezaan', 'ricotta'), (402, 25, 0.4, 33, 0), 1.05, None),
    (('melk', 'milk', 'room', 'cream', 'yoghurt', 'kwark', 'curd'), (64, 3.4, 4.8, 3.3, 0), 1.03, None),
    (('kip', 'chicken', 'rund', 'beef', 'varkens', 'pork', 'gehakt', 'lams', 'kalkoen', 'turkey',
      'spek', 'bacon', 'ham', 'worst', 'sausage', 'vlees', 'meat', 'dij', 'thigh'), (203, 20, 0, 13, 0), 1.05, 120),
    (('vis', 'fish', 'zalm', 'salmon', 'tonijn', 'tuna', 'kabeljauw', 'cod', 'garnal', 'shrimp', 'ansjovis',
      'sardine', 'heel', 'schelpdier', 'oester', 'mossel'), (160, 18, 0, 9, 0), 1.05, 100),
    (('ei', 'egg'), (155, 13, 1.1, 11, 0), 1.03, 50),
    (('linzen', 'lens', 'kikkererwten', 'chickpea', 'bonen', 'beans', 'erwten', 'peas', 'sojabonen'), (127, 8.7, 22.8, 0.5, 6.4), 1.0, None),
    (('gekookte rijst', 'cooked rice', 'gekookt'), (130, 2.7, 28, 0.3, 0.4), 1.0, None),
    (('rijst', 'rice', 'pasta', 'couscous', 'quinoa', 'bulgur', 'noedel', 'noodle', 'udon', 'havermout', 'oats',
      'bloem', 'meel', 'flour', 'gries', 'granen', 'grain'), (360, 12, 72, 1.5, 3), 0.7, None),
    (('brood', 'bread', 'boterham', 'wrap', 'tortilla', 'paneermeel', 'broodkruim'), (265, 9, 49, 3.5, 2.7), 0.3, 35),
    (('amandel', 'almond', 'hazelnoot', 'hazelnut', 'walnoot', 'walnut', 'pinda', 'peanut', 'cashew',
      'sesam', 'sesame', 'zonnebloemzaad', 'chia', 'lijnzaad', 'noot', 'noten', 'nut', 'zaad', 'seed'), (600, 15, 20, 50, 6), 0.6, None),
    (('ui', 'onion', 'tomaat', 'tomato', 'paprika', 'pepper', 'wortel', 'carrot', 'broccoli', 'courgette',
      'zucchini', 'aubergine', 'eggplant', 'pompoen', 'aardappel', 'potato', 'knoflook', 'garlic', 'gember',
      'ginger', 'prei', 'leek', 'selderij', 'celery', 'kool', 'cabbage', 'asperge', 'asparagus',
      'champignon', 'paddenstoel', 'mushroom', 'komkommer', 'cucumber', 'sla', 'lettuce', 'spinazie', 'bosui', 'bosuitjes',
      'spinach', 'boerenkool', 'kale', 'spruit', 'spruitje', 'bloemkool', 'cauliflower', 'mais', 'corn',
      'doperwt', 'peul', 'zucchini', 'biet', 'beetroot', 'radijs', 'radish'), (35, 1.5, 6, 0.3, 2.5), 1.0, None),
    (('appel', 'apple', 'peer', 'pear', 'banaan', 'banana', 'sinaasappel', 'orange', 'citroen', 'lemon',
      'limoen', 'lime', 'mango', 'ananas', 'pineapple', 'aardbei', 'strawberry', 'druif', 'grape',
        'abrikoos', 'apricot', 'perzik', 'peach', 'kers', 'cherry', 'mandarijn', 'mandarin', 'fruit', 'granaatappel'), (50, 0.5, 13, 0.2, 2.5), 1.0, None),
    (('saus', 'sauce', 'sojasaus', 'soy', 'ketchup', 'mayonaise', 'mayonnaise', 'mosterd', 'mustard',
      'gochujang', 'sriracha', 'tahini', 'tahin', 'pindakaas', 'peanut butter', 'tapenade', 'dressing',
      'bbq', 'curry pasta', 'currypaste'), (120, 3, 12, 6, 1), 1.1, None),
    (('koffie', 'coffee', 'thee', 'tea', 'water', 'frisdrank', 'cola', 'bier', 'beer', 'wijn', 'wine', 'sap', 'juice'), (10, 0.2, 1, 0, 0), 1.0, None),
    (('peper', 'pepper', 'zout', 'salt', 'poeder', 'powder', 'kruid', 'spice', 'komijn', 'cumin', 'kurkuma',
      'turmeric', 'kaneel', 'cinnamon', 'oregano', 'basilicum', 'dille', 'dill', 'tijm', 'thyme',
      'laurier', 'bay', 'peterselie', 'parsley', 'koriander', 'coriander', 'nootmuskaat', 'nutmeg',
      'steranijs', 'kardemom', 'foelie', 'chili', 'peperkoek', 'sumak'), (250, 8, 55, 2, 10), 0.6, None),
]
# Priority is list order; within a category the longest keyword wins.
# Matching is word-boundary based, so e.g. 'boter' never matches 'boterham'.
_FALLBACK_SORTED = [(tuple(sorted(kws, key=len, reverse=True)), n, d, p) for kws, n, d, p in _FALLBACK]

# Per-piece grams for count units, by keyword (checked longest first).
_PIECES = [('boterham', 35), ('brood', 35), ('sinaasappel', 130), ('mandarijn', 60), ('citroen', 80),
           ('bosuitjes', 15), ('bosui', 15),
           ('limoen', 50), ('paprika', 150), ('avocado', 150), ('komkommer', 150), ('tomaat', 120),
           ('aardappel', 150), ('appel', 150), ('peer', 150), ('banaan', 120), ('mango', 150),
           ('ananas', 150), ('prei', 150), ('courgette', 200), ('aubergine', 250), ('pompoen', 200),
           ('wortel', 100), ('selderij', 40), ('ui', 110), ('champignon', 30), ('paddenstoel', 30),
           ('knoflook', 5), ('gember', 10), ('peterselie', 20), ('bieslook', 10), ('ei', 50),
           ('garnal', 12), ('zalm', 100), ('kipfilet', 120), ('champignons', 30)]


def _text(name):
    return ' ' + re.sub(r'[^a-zà-ÿ]+', ' ', str(name or '').casefold()) + ' '


def _lookup(name):
    text = _text(name)
    for key in _KEYS:
        if ' ' + key + ' ' in text or ' ' + key + 's ' in text or key in ('ei',) and re.search(r'\bei\b', text):
            return TABLE[key]
    return None


def _fallback(name):
    """Category profile for a name not in TABLE, or None when unclassifiable."""
    text = _text(name)
    for keywords, nutrients, density, piece in _FALLBACK_SORTED:
        for kw in keywords:
            if ' ' + kw + ' ' in text or ' ' + kw + 's ' in text or kw in ('ei', 'ui') and re.search(r'\b' + kw + r'\b', text):
                return (*nutrients, density, piece)
    # Compound names ('pistachenoten', 'granaatappelpitjes'): substring match
    # for keywords long enough not to misfire.
    for keywords, nutrients, density, piece in _FALLBACK_SORTED:
        for kw in keywords:
            if len(kw) >= 4 and kw not in ('ei', 'ui') and kw in text:
                return (*nutrients, density, piece)
    return None


def _entry(name):
    """Direct table entry, else category fallback; both are 7-tuples."""
    return _lookup(name) or _fallback(name)


def _piece_grams(name, entry):
    if entry and entry[6]:
        return entry[6]
    text = _text(name)
    for keyword, grams in sorted(_PIECES, key=lambda p: len(p[0]), reverse=True):
        if ' ' + keyword + ' ' in text or ' ' + keyword + 's ' in text or keyword in ('ei', 'ui') and re.search(r'\b' + keyword + r'\b', text):
            return grams
    return None


def grams_for(item):
    """Grams for one stored ingredient, or None when the amount is unknown."""
    qty, unit, entry = item.get('qty'), str(item.get('unit') or ''), _entry(item.get('name') or '')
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
    if unit == '':
        piece = _piece_grams(item.get('name') or '', entry)
        return qty * piece if piece else None
    return None


def key(name):
    """Normalised name used to match manual corrections to ingredients."""
    return _text(name).strip()


def _num(value, limit, label):
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'Controleer {label} bij de voedingswaarden.')
    if not 0 <= v <= limit:
        raise ValueError(f'Controleer {label} bij de voedingswaarden.')
    return v


def validate(values):
    """Clean manual corrections for storage: [{name, grams, per100}].

    `grams` may be 0 to leave an ingredient out of the estimate; `per100` is
    (kcal, protein, carbs, fat, fiber) per 100 g. Entries without either are
    dropped.
    """
    if values is None:
        return []
    if not isinstance(values, list):
        raise ValueError('Controleer de voedingswaarden.')
    out = []
    for v in values:
        if not isinstance(v, dict):
            raise ValueError('Controleer de voedingswaarden.')
        name = str(v.get('name') or '').strip()
        if not name or len(name) > 150:
            raise ValueError('Controleer de namen bij de voedingswaarden.')
        grams = v.get('grams')
        grams = None if grams in (None, '') else _num(grams, 100000, 'de grammen')
        per100 = v.get('per100')
        if per100 not in (None, ''):
            if not isinstance(per100, (list, tuple)) or len(per100) != 5:
                raise ValueError('Geef per 100 g: kcal, eiwit, koolhydraten, vet en vezels.')
            per100 = [_num(x, 900, 'de waarden per 100 g') for x in per100]
        else:
            per100 = None
        if grams is None and per100 is None:
            continue
        entry = dict(name=name, grams=grams)
        if per100 is not None:
            entry['per100'] = per100
        out.append(entry)
    return out


def _corrections(recipe):
    out = {}
    for v in validate(recipe.get('nutrition')):
        out[key(v['name'])] = v
    return out


def breakdown(recipe):
    """Per-ingredient build-up of the nutrition estimate.

    Each row carries the grams and per-100 g values actually used, where they
    came from (`override`, `table`, `category` or None) and the contribution
    to the recipe totals. Manual corrections in recipe['nutrition'] win over
    the computed values.
    """
    servings = max(1, int(recipe.get('servings') or 1))
    corrections = _corrections(recipe)
    totals = [0.0] * 5
    direct = approximate = unknown = 0.0
    rows = []
    for item in recipe.get('ingredients', []):
        name = item.get('name') or ''
        text = key(name)
        override = corrections.get(text)
        entry = _entry(name)
        grams = override['grams'] if override and override.get('grams') is not None else grams_for(item)
        per100 = override.get('per100') if override and override.get('per100') else (list(entry[:5]) if entry else None)
        source = 'override' if override and (override.get('grams') is not None or override.get('per100')) else \
            'table' if _lookup(name) else 'category' if entry else None
        row = dict(name=name, qty=item.get('qty'), unit=item.get('unit') or '', grams=grams, per100=per100, source=source)
        if grams is None or per100 is None:
            row['contribution'] = None
            if grams is not None:
                unknown += grams
            rows.append(row)
            continue
        if source == 'table':
            direct += grams
        elif source == 'category':
            approximate += grams
        elif source == 'override':
            if _lookup(name):
                direct += grams
            else:
                approximate += grams
        share = [grams / 100 * v for v in per100]
        for j in range(5):
            totals[j] += share[j]
        row['contribution'] = [round(v, 1) for v in share]
        rows.append(row)
    weighed = direct + approximate + unknown
    covered = round((direct + approximate) / weighed, 2) if weighed > 0 else 0
    return dict(servings=servings, rows=rows, totals=[round(t, 1) for t in totals],
                perServing=[round(t / servings, 1) for t in totals], covered=covered,
                direct=round(direct / weighed, 2) if weighed > 0 else 0,
                approximate=sorted(set(r['name'] for r in rows if r['source'] == 'category')),
                unknown=sorted(set(r['name'] for r in rows if r['contribution'] is None)))


def estimate(recipe):
    """Per-serving nutrition for a legacy()-shaped recipe, or None if too sparse."""
    data = breakdown(recipe)
    if data['covered'] < 0.5:
        return None
    per = data['perServing']
    return dict(kcal=int(round(per[0])), protein=per[1], carbs=per[2], fat=per[3], fiber=per[4],
                perServing=True, servings=data['servings'], covered=data['covered'], direct=data['direct'],
                approximate=data['approximate'][:5], unknown=data['unknown'][:5], estimated=True)
