"""Rank recipes by what the cook already has at home."""
import re

STOP = set('verse vers fijngesneden gesneden gehakte gehakt gemalen poedersaus van de het een met zonder klein groot dik dun gemengd'.split())


def _tokens(text):
    return {t for t in re.findall(r'[a-zà-ÿ]{3,}', text.casefold()) if t not in STOP}


def rank(recipes, have, limit=10):
    """Return recipes sorted by pantry match, with matched/missing names."""
    wanted = _tokens(' '.join(have))
    if not wanted:
        return []
    out = []
    for recipe in recipes:
        items = [i for i in recipe.get('ingredients', []) if not i.get('water')]
        if not items:
            continue
        matched, missing = [], []
        for item in items:
            (matched if _tokens(str(item.get('name', ''))) & wanted else missing).append(item.get('name', ''))
        score = len(matched) / len(items)
        out.append(dict(recipe=recipe, matched=matched, missing=missing,
                        match=round(score, 2), have=len(matched), need=len(items)))
    out.sort(key=lambda x: (-x['match'], len(x['missing']), x['recipe'].get('minutes', 0)))
    return out[:limit]
