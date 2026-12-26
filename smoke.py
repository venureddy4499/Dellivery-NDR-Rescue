"""Read-only sandbox smoke test. No writes, only the opening message."""
import os
import httpx
from dotenv import load_dotenv
from tms import TMS, TmsError

load_dotenv()
key = os.getenv('TMS_API_KEY')
if not key:
    raise SystemExit('Run python sandbox.py first.')
try:
    event = next(TMS(key).events(), None)
    if not event:
        raise SystemExit('No open shipments.')
    url = os.getenv('APP_URL', 'http://127.0.0.1:8000').rstrip('/')
    if not url.startswith(('https://', 'http://127.0.0.1:')):
        raise SystemExit('Set APP_URL to your own HTTPS deployment or use localhost.')
    reply = httpx.post(url+'/api/eval/conversations', timeout=90,
                       json={'awb': event['awb'], 'tms_api_key': key})
    reply.raise_for_status()
    data = reply.json()
    assert data.get('conversation_id') and isinstance(data.get('messages'), list)
    print('Start hook OK. Number of opening messages:', len(data['messages']))
except (httpx.HTTPError, TmsError, ValueError, AssertionError):
    raise SystemExit('Smoke check failed. Verify ENABLE_EVAL=true, URL, server and sandbox availability.')
