"""Conservative evidence labels, independent of the mention count."""
import re

from .prompts import alias_pattern

VERSION = '1.1.1'
POSITIVE = 'Positive/Recommended'
MENTION = 'Mentioned'
NEGATIVE = 'Negative'
REVIEW = 'Needs review'
ABSENT = 'Not mentioned'
LABELS = (POSITIVE, MENTION, NEGATIVE, REVIEW, ABSENT)
CLAIM = re.compile(r'[$€£₽]|免費|支援|價格|費用|限制|無限|\b(?:gratis|precio|cuesta|incluye|admite|бесплатно|цена|стоит|поддерживает|free|costs?|pricing|priced|plans?|supports?|offers?|includes?|requires?|'
                   r'lacks?|limits?|unlimited|guarantees?|compliant|never|always|only|\d+)\b', re.I)
UNCERTAIN = re.compile(r"可能|也許|或許|不一定|如果|是否|？|\b(?:возможно|может|если|quizás|quizá|depende|si|podría|perhaps|maybe|might|may|could|possibly|unsure|unclear|if|whether|depends|"
                       r"allegedly|arguably|supposedly|wouldn['’]t necessarily)\b|\?", re.I)
NEG_BEFORE = re.compile(r"(?:不推薦|不建議(?:使用)?|避免使用|\b(?:не рекомендую|избегайте|no recomiendo|evita|evite))\s*$|"
                        r"(?:\b(?:avoid|skip|stay away from)|\b(?:do not|don['’]t|would not|wouldn['’]t|"
                        r"cannot|can['’]t|never|not) (?:recommend|choose|use|pick|suggest))\s+$", re.I)
NEG_AFTER = re.compile(r"^\s*(?:並不適合|不適合|不值得推薦)|^\s+(?:не подходит|no es recomendable)\b|"
                       r"^\s+(?:is|was|would be)\s+(?:not (?:a good fit|recommended|suitable)|"
                       r"(?:a )?(?:poor|bad) (?:choice|fit)|unsuitable|worse than|to be avoided)\b", re.I)
POS_BEFORE = re.compile(r"^(?:я рекомендую|рекомендую|я бы выбрал|выбрал бы|берите|выберите|recomiendo|te recomiendo|(?:yo )?elegiría|elige|我推薦|推薦|我會選擇|我會選|首選|我建議使用)\s*$|"
                        r"(?:^|[;:]\s*|\b(?:i|we)(?: would|['’]d)?\s+)(?:(?:highly|strongly|definitely) )?"
                        r"(?:recommend|choose|pick|prefer|suggest|go with)\s+$|\b(?:my|our) (?:top |first )?"
                        r"(?:choice|pick|recommendation) (?:is|:)\s+$", re.I)
POS_AFTER = re.compile(r"^\s*(?:是我的首選|是最佳選擇)|^\s+(?:es mi primera opción|es mejor que|лучше чем|лучше, чем)\b|"
                       r"^\s+(?:is|would be)\s+(?:(?:(?:my|our) (?:top |first |best |better )?|"
                       r"the (?:top|first|best|better) )(?:pick|choice|recommendation|option|fit)|"
                       r"better than|highly recommended)\b", re.I)


def direction(sentence, hit):
    # Only examine expressions immediately attached to this occurrence, never a
    # sentence-wide sentiment score (especially important for comparisons).
    before = re.split('[;；]', sentence[:hit.start()])[-1].replace('*', '').replace('`', '').lstrip()
    after = re.split('[;；]', sentence[hit.end():])[0].replace('*', '').replace('`', '')
    if UNCERTAIN.search(before + ' ' + after) or re.search(r"(?:\bno evita|\bне избегайте|不要避免使用|\b(?:not|never|don['’]t)\s+(?:avoid|skip))\s*$", before, re.I):
        return REVIEW
    if NEG_BEFORE.search(before) or NEG_AFTER.match(after):
        return NEGATIVE
    if re.search(r"\b(?:not|never|neither|nor|isn['’]t|wouldn['’]t|don['’]t|can['’]t)\b", before, re.I) or re.match(
            r"^\s+(?:is not|isn['’]t|might|may|could)\b", after, re.I):
        return REVIEW
    if POS_BEFORE.search(before) or POS_AFTER.match(after):
        if (re.search(r'\b(?:and|or|than|over|avoid|skip)\s*$', before, re.I)
                or re.match(r"^\s+(?:and|or|alternatives?|competitors?|replacements?)\b|^['’]s\b", after, re.I)):
            return REVIEW
        return POSITIVE
    if re.search(r'\b(?:recommend|prefer|choose|avoid|pick)\s+$', before, re.I):
        return REVIEW
    return MENTION


def classify(answer, aliases):
    pattern = alias_pattern(aliases)
    evidence, labels = [], set()
    for sentence in re.split(r'(?<=[.!?])\s+|(?<=[。！？])\s*|[\r\n]+', answer):
        hits = list(pattern.finditer(sentence))
        if hits:
            evidence.append(sentence)
            labels.update(direction(sentence, hit) for hit in hits)
    if not labels:
        label = ABSENT
    elif REVIEW in labels or {POSITIVE, NEGATIVE} <= labels:
        label = REVIEW
    else:
        label = next(item for item in (NEGATIVE, POSITIVE, MENTION) if item in labels)
    return {'label': label, 'evidence': evidence,
            'manual_check': any(CLAIM.search(s) for s in evidence)}
