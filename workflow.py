import os
import time
from hashlib import sha256
from uuid import uuid4

from agent import decide, summary
from greetings import greeting, LANGUAGES
from phrases import say
from storage import guard, load, save
from tms import TMS, TmsError


def add(c, who, text):
    c['history'].append({'who': who, 'text': text, 'at': time.time()})


def open_case(room, reason, language, *, event=None, key='', opted=False):
    event = event or {}
    token = key + '|' + event.get('ndr_id', uuid4().hex) + '|' + event.get('awb', '')
    cid = sha256(token.encode()).hexdigest() if key else uuid4().hex
    with guard(cid):
        c = load(cid)
        if c:
            if opted and c['status'] != 'stopped':
                c.update(status='stopped', pending=None, proposal=None)
                add(c, 'system', 'TMS opt-out detected')
                save(c)
            return c
        c = dict(id=cid, ndr_id=event.get('ndr_id', cid), room=room, reason=reason, lang=language if language in LANGUAGES else 'en',
                 awb=event.get('awb', 'DEMO-' + cid[:6].upper()), brand=event.get('brand', 'Practice'),
                 city=event.get('address', {}).get('city', 'Chennai'), key=key,
                 created=time.time(), history=[], status='stopped' if opted else 'open',
                 proposal=None, pending=None, reminded=False, replied=False)
        add(c, 'system', 'NDR received · ' + reason)
        if event.get('attempted_at'):
            add(c, 'system', 'Courier attempt · ' + event['attempted_at'])
        if not opted:
            add(c, 'bot', greeting(reason, language))
        else:
            add(c, 'system', 'Already opted out')
        save(c)
        return c


def pin_ok(c, pin):
    if not c['key']:
        return pin != '999999'  # Only a practice stub. Real cases always call TMS.
    result = TMS(c['key']).request('/pincodes/' + pin)
    return result.get('serviceable') is True and result.get('valid', True) is True


def apply_pending(c):
    action = c['pending']
    kind, body = action['kind'], action['body']
    if c['key']:
        try:
            TMS(c['key']).request('/shipments/' + c['awb'] + '/' + kind,
                                  body=body, action_id=action['id'])
        except TmsError:
            action['tries'] += 1
            add(c, 'system', 'Write unverified · ' + kind)
            if kind != 'opt-out' and action['tries'] == 1:
                add(c, 'bot', say(c, 'wait'))
            save(c)
            return
    add(c, 'system', ('TMS accepted' if c['key'] else 'Simulated') + ' · ' + kind)
    if kind != 'opt-out':
        reply = say(c, 'done') + ' · ' + summary(c)
        add(c, 'bot', reply if c['key'] else reply + '. ' + say(c, 'demo'))
    c.update(outcome=kind, status='stopped' if kind == 'opt-out' else 'resolved',
             finished=time.time(), pending=None, proposal=None)
    save(c)


def receive(c, text):
    import re
    from agent import STOP
    if c['status'] == 'stopped':
        return
    stop = re.search(STOP, text.strip(), re.I)
    if c['status'] in ('closed', 'resolved', 'verifying') and not stop:
        return
    add(c, 'customer', text)
    c['replied'] = True
    if c['status'] == 'human' and not stop:
        save(c)
        return
    try:
        reply = decide(c, text, lambda pin: pin_ok(c, pin))
    except TmsError:
        c.update(status='human', proposal=None)
        add(c, 'system', 'PIN service unavailable')
        reply = say(c, 'human')
    if reply is not None:
        if c['status'] == 'confirm':
            add(c, 'system', 'Waiting for confirmation · ' + c['proposal'][0])
        add(c, 'bot', reply)
        save(c)
        return
    kind, body = c['proposal']
    if c.get('pending'):
        add(c, 'system', 'Earlier write requires manual reconciliation')
    c['status'] = 'stopped' if kind == 'opt-out' else 'verifying'
    c['pending'] = dict(id=uuid4().hex, kind=kind, body=body, tries=0)
    add(c, 'system', 'Opt-out requested' if stop else 'Confirmed by customer · ' + kind)
    save(c)  # Commit the ID before the network call. Retrying reuses this ID.
    apply_pending(c)


def tick(cid, now=None):
    with guard(cid):
        c = load(cid)
        if c['pending']:
            if c['pending']['tries'] < 3:
                apply_pending(c)
            return
        if c['status'] != 'open' or c['replied']:
            return
        now = now or time.time()
        if not c['reminded'] and now - c['created'] >= int(os.getenv('REMINDER_SECONDS', '1800')):
            c['reminded'] = now
            add(c, 'bot', say(c, 'reminder'))
            save(c)
        elif c['reminded'] and now - c['reminded'] >= int(os.getenv('HANDOFF_SECONDS', '1800')):
            c.update(status='human', intent='no_reply')
            add(c, 'system', 'No reply after one reminder · handed to ops')
            save(c)
