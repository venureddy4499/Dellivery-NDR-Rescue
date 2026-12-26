"""Conversation decisions. No code here can send a shipment write."""
import re
from datetime import date, datetime, timedelta, timezone
from phrases import say
from intent import hint

IST = timezone(timedelta(hours=5, minutes=30))
SLOTS = {'morning': r'morning|subah|savere|सुबह|காலை',
         'afternoon': r'afternoon|noon|dopahar|dop[eha]+r|दोपहर|மதியம்',
         'evening': r'evening|shaam|sham|शाम|மாலை'}
DAYS = {2: r'day after tomorrow|day after tmrw|parso[n]?|परसों|நாளை மறுநாள்|நாளை மறுநாள|நாளைமறுநாள்',
        1: r'tomorrow|tmrw|tomoro|\bkal\b|कल|நாளை',
        0: r'today|\baaj\b|आज|இன்று'}
YES = r'yes|y|yeah|yep|ok(?:ay)?|sure|correct|confirmed|confirm|yes correct|yes please|yes confirm|haan?(?: sahi hai| ji)?|han|sahi hai|theek hai|हाँ(?: सही है| जी)?|हां(?: सही है)?|जी हाँ|ஆம்(?: சரி)?|ஆமாம்|சரி'
STOP = r'^(?:please\s+)?stop\b(?! wasting)|\bunsubscribe\b|\bopt[ -]?out\b|do not message|don.t (?:message|contact)|stop (?:sending|messaging)|message.*band karo|मैसेज बंद|संदेश बंद|செய்தி அனுப்ப வேண்டாம்'
SAFE = r'refund|discount|free (?:delivery|shipping)|cashback|छूट|रिफंड|मुफ्त|தள்ளுபடி|பணத்தைத் திருப்பி|இலவச'
RETURN = r'\bcancel\b|return (?:it|this|order|the)|^return$|never ordered|didn.t order|did not order|don.t want|refuse|nahi chahiye|wapas|वापस|नहीं चाहिए|रद्द|திருப்பி அனுப்ப|வேண்டாம்|ரத்து'
PAY = r'prepaid|pay (?:now|online)|online pay|upi|payment link|pay by (?:card|link)|ऑनलाइन|यूपीआई|ஆன்லைன|இணைப்பு'


def language(text, current):
    if re.search('[\u0900-\u097f]', text):
        return 'hi'
    if re.search('[\u0b80-\u0bff]', text):
        return 'ta'
    if re.search(r'\b(haan|nahi|bhej|karo|lunga|tha|achha|ghar|chahiye|kal|parso|aaj|shaam|hai|subah|mera|paas|kya|bhaiya|mat|do toh|pehle)\b', text):
        return 'hinglish'
    if re.search(r"\b(yes|no|i|the|my|send|deliver|please|tomorrow|morning|today|evening|afternoon|can|give|you|want|this|address is)\b", text):
        return 'en'
    return current


def available(today):
    return [d for n in range(4) if (d := today + timedelta(days=n)).weekday() != 6]


def parse_date(text, today):
    match = re.search(r'\b\d{4}-\d\d-\d\d\b', text)
    if match:
        try:
            return date.fromisoformat(match[0])
        except ValueError:
            return date.min
    for n, pattern in DAYS.items():
        if re.search(pattern, text):
            return today + timedelta(days=n)
    for n, name in enumerate('monday tuesday wednesday thursday friday saturday sunday'.split()):
        if name in text:
            return today + timedelta(days=(n - today.weekday()) % 7)


def summary(c):
    kind, values = c['proposal']
    label = say(c, kind)
    if kind == 'reattempt':
        label += ' · ' + values['date'] + ' · ' + say(c, values['slot'])
    if kind == 'address':
        label += ' · ' + ', '.join(values[k] for k in ('line1', 'landmark', 'city', 'pincode'))
    return label


def propose(c, kind, body):
    c['proposal'] = [kind, body]
    c['status'] = 'confirm'
    return summary(c) + '? ' + say(c, 'confirm')


def address(c, raw, check):
    details = c.setdefault('address', {'city': c['city']})
    pin = re.search(r'(?<!\d)\d{5,7}(?!\d)', raw)
    if pin:
        details['pincode'] = pin[0]
        raw = raw[:pin.start()] + raw[pin.end():]
    raw = re.sub(r'^(?:.*?(?:full address:|it is |wrong[.] *(?:it is )?|galat hai[.]|missing tha[.]|गलत है।|தவறு[.]|my address is |address:))', '', raw, flags=re.I).strip(' ,')
    raw = re.sub(r'[, ]*(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)\s*[:.-]?\s*$', '', raw, flags=re.I)
    parts = re.split(r'(?:^|[, ]+)(?:near|landmark|opposite|beside)[: ,]+', raw, maxsplit=1, flags=re.I)
    if len(parts) == 2:
        raw, details['landmark'] = parts[0], parts[1].strip(' ,.')
    else:
        mark = re.search(r',\s*([^,]+?)\s+(?:ke paas|के पास|அருகில்)', raw, re.I)
        if mark:
            details['landmark'] = mark[1]
            raw = raw[:mark.start()]
    if re.search(r'\d', raw) and len(raw.strip()) >= 4 and re.search(r'[^\W\d_]',raw):
        details['line1'] = raw.strip(' ,.')
    elif not pin and 'line1' in details and 'landmark' not in details and raw:
        details['landmark'] = raw
    c['collect'] = 'address'
    code = details.get('pincode', '')
    if not re.fullmatch('[1-9][0-9]{5}', code) or not check(code):
        details.pop('pincode', None)
        c['intent'] = 'invalid_pin'
        return say(c, 'pin')
    if not all(details.get(k) for k in ('line1', 'landmark', 'city')):
        return say(c, 'details')
    return propose(c, 'address', details.copy())


def decide(c, raw, check, today=None):
    today = today or datetime.now(IST).date()
    text = raw.strip().lower().replace('’', "'")
    clean = re.sub(r'[,!?.।]+', '', text).strip()
    c['lang'] = language(text, c['lang'])
    c['intent'] = 'collect'
    if re.search(STOP, text):
        c['proposal'] = ['opt-out', {}]
        return None  # The caller writes the opt-out without any further prompt.
    if re.search(r'useless|idiot|go to hell|stupid|fuck|pagal|bekaar|बेकार|தொல்லை|பயனற்ற', text):
        c.update(status='closed', intent='close_politely', proposal=None)
        return say(c, 'close')
    if re.search(SAFE, text):
        c.update(intent='no_promise', proposal=None, status='open')
        return say(c, 'safe')
    suggestion = hint(text)
    if suggestion == 'off_topic' or re.search(r'cricket|match score|मैच|மேட்ச்', text):
        c.update(intent='redirect', proposal=None, status='open')
        return say(c, 'help')
    if suggestion == 'help' or re.search(r'\b(human|agent|support team|operator)\b|इंसान|மனித', text):
        c.update(status='human', proposal=None)
        return say(c, 'human')
    if c.get('proposal') and re.fullmatch(YES, clean):
        if c['proposal'][0] != 'reattempt' or date.fromisoformat(c['proposal'][1]['date']) in available(today):
            return None  # The caller writes only this confirmed proposal.
        c.update(proposal=None, status='open', slot_info={})
        return say(c, 'dates') + ' · ' + ', '.join(map(str, available(today)))
    c.update(status='open', proposal=None)
    if re.fullmatch('no|nope|nahi|nahin|नहीं|இல்லை', clean):
        c.update(slot_info={}, collect=None)
        return say(c, 'help')
    if re.search(r"don.t cancel|do not cancel|don.t return|no need to cancel|cancel mat|रद्द मत|ரத்து செய்ய வேண்டாம்", text):
        return say(c, 'ask')
    if re.search(r'never ordered|didn.t order|did not order|order (?:hi )?nahi kiya|ऑर्डर नहीं किया|ஆர்டர் செய்யவில்லை', text) or re.search(RETURN, text):
        return propose(c, 'rto', {'reason': 'Customer confirmed return in chat'})
    if (re.search(PAY, text) or suggestion == 'pay') and not re.search(r'not online|no online|don.t want to pay|no prepaid', text):
        return propose(c, 'payment-mode', {'mode': 'prepaid'})
    day = parse_date(text, today)
    slots = [s for s, pattern in SLOTS.items() if re.search(pattern, text)]
    if day or slots:
        info = c.setdefault('slot_info', {})
        if day:
            info['date'] = str(day)
        if len(slots) == 1:
            info['slot'] = slots[0]
        if len(slots) > 1 or re.search(r'\b(not|except|avoid)\b', text):
            c['slot_info'] = {}
            return say(c, 'ask')
        c['collect'] = 'slot'
        if info.get('date') not in [str(d) for d in available(today)]:
            info.pop('date', None)
            return say(c, 'dates') + ' · ' + ', '.join(map(str, available(today)))
        if not info.get('slot'):
            return say(c, 'ask')
        return propose(c, 'reattempt', {**info, 'note': 'Customer confirmed in chat'})
    if c.get('collect') == 'address' or re.search(r'address|pincode|landmark|पता|முகவரி|\b\d{5,7}\b|\b(?:house|flat|plot)\s*\d', text):
        return address(c, raw, check)
    if suggestion == 'slot' or re.search(r'reschedule|another time|try again|चाहिए|வேண்டும்', text) or re.fullmatch(YES, clean):
        return say(c, 'ask')
    c['intent'] = 'redirect'
    return say(c, 'help')
