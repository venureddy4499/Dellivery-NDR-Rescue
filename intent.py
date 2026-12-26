"""Small local nearest-neighbour model for hints. It cannot confirm a shipment."""
import re
from collections import Counter
from math import sqrt

EXAMPLES = {
    'off_topic': ['cricket score live', 'who won the match', 'aaj ka match', 'match results',
                  'आज मैच का स्कोर', 'இன்று மேட்ச் முடிவு', 'weather today', 'stock price today'],
    'pay': ['could i pay digitally', 'send payment url', 'card payment please', 'pay using a card',
            'make this pre paid', 'digital payment link', 'can i prepay'],
    'slot': ['try another day', 'can i change delivery time', 'could we reschedule',
             'please come back later', 'pick a different slot'],
    'help': ['speak to someone', 'talk to a person', 'talk to your manager', 'connect me to a person']
}


def vector(text):
    clean = re.sub(r'\d+', ' ', text.lower())
    return Counter(clean[i:i+3] for i in range(len(clean) - 2))


def magnitude(v):
    return sqrt(sum(n ** 2 for n in v.values())) or 1


examples = [(label, vector(line)) for label, lines in EXAMPLES.items() for line in lines]


def hint(text):
    query = vector(text)
    def similarity(v):
        return sum(query[k] * v[k] for k in v) / (magnitude(query) * magnitude(v))
    score, label = max((similarity(v), label) for label, v in examples)
    return label if score >= (0.40 if label == 'off_topic' else 0.66) else None
