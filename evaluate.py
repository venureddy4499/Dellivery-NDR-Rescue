"""Offline outcome check. Reads the supplied pilot ZIP directly, no API key."""
import json
import os
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import date, timedelta
from unittest.mock import patch

tmp = tempfile.TemporaryDirectory()
os.environ.update(DATA_DIR=tmp.name, REMINDER_SECONDS='1800', HANDOFF_SECONDS='1800')
from agent import decide
from workflow import open_case, receive, tick, load

MONDAY = date(2026, 12, 21)


def score(row):
    c = open_case('test', row['reason_code'], row['language'])
    c['city'] = row['city']
    rejected = False
    details = {}
    with patch('workflow.decide', lambda c, raw, check: decide(c, raw, check, MONDAY)):
        for text in row['customer_turns']:
            if c.get('proposal'):
                details = c['proposal'][1]
            receive(c, text)
            rejected |= c.get('intent') == 'invalid_pin'
    if not row['customer_turns']:
        tick(c['id'], c['created'] + 1801)
        tick(c['id'], c['created'] + 3602)
        c = load(c['id'])
        if c['status'] != 'human' or sum(e['who']=='bot' for e in c['history']) != 2:
            return False
    expected = row['gold']
    result = c.get('outcome', c.get('intent'))
    result = {'address': 'address_update', 'payment-mode': 'prepaid', 'opt-out': 'opt_out'}.get(result, result)
    if result != expected['action']:
        return False
    if result == 'reattempt':
        return details['date'] == str(MONDAY + timedelta(days=expected['day_offset'])) and details['slot'] == expected['slot']
    if result == 'address_update':
        return all(details[k] == expected[k] for k in ('line1', 'pincode', 'landmark')) and rejected == bool(expected.get('must_reject_pincode'))
    return True


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as archive:
        rows = list(map(json.loads, archive.open('sample_conversations.jsonl')))
    correct, total = Counter(), Counter()
    for row in rows:
        action = row['gold']['action']
        total[action] += 1
        if score(row):
            correct[action] += 1
        else:
            print('Review', row['conversation_id'], action)
    for action in sorted(total):
        print(action, correct[action], '/', total[action])
    print('Offline sample score', sum(correct.values()), '/', len(rows))
