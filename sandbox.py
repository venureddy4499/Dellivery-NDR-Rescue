"""Run locally to provision a test tenant, then read one open NDR."""
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv, set_key

from greetings import greeting
from tms import BASE, TMS, TmsError

env = Path(__file__).with_name('.env')
load_dotenv(env)
key = os.getenv('TMS_API_KEY')
try:
    if not key:
        response = httpx.post(BASE + '/sandbox/tenants', json={'name':'ndr-rescue-dev'}, timeout=25)
        response.raise_for_status()
        key = response.json()['api_key']
        set_key(str(env), 'TMS_API_KEY', key)
    event = next(TMS(key).events(), None)
except httpx.HTTPStatusError as error:
    raise SystemExit(f'Tenant setup returned HTTP {error.response.status_code}. Practice still works. Try again later.')
except (TmsError, httpx.TransportError):
    raise SystemExit('Could not reach TMS. Use practice while the service recovers.')
if not event:
    raise SystemExit('No open NDRs in this sandbox.')
print('First open AWB:', event['awb'])
print('Reason:', event['reason_code'])
print(greeting(event['reason_code'], event['customer'].get('preferred_language')))
