import os
import re
import secrets
import threading
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from statistics import median

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, SecretStr

from agent import IST, SAFE, available
from greetings import LANGUAGES, OPENINGS, greeting
from storage import guard, ids, load, save
from tms import TMS, TmsError
from workflow import add, open_case, receive, tick


def timer(stop):
    while not stop.wait(10):
        for cid in ids():
            if stop.is_set():
                return
            tick(cid)


def poll(stop):
    tms = TMS(os.environ['TMS_API_KEY'])
    while not stop.is_set():
        try:
            known = {c['ndr_id'] for c in map(load, ids('sandbox')) if c['key'] == tms.key}
            for event in tms.events():
                if stop.is_set():
                    return
                if event['ndr_id'] in known:
                    continue
                shipment = tms.request('/shipments/' + event['awb'])
                open_case('sandbox', event['reason_code'], event['customer'].get('preferred_language'),
                          event=event, key=tms.key, opted=shipment.get('opted_out') is not False)
                if stop.wait(3):
                    return
        except TmsError:
            pass
        stop.wait(90)


@asynccontextmanager
async def lifespan(app):
    stop = threading.Event()
    threading.Thread(target=timer, args=(stop,), daemon=True).start()
    if os.getenv('POLL_TMS') == 'true' and os.getenv('TMS_API_KEY'):
        threading.Thread(target=poll, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(title='NDR Rescue', lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({'detail': 'Check the request fields.'}, status_code=422)


@app.exception_handler(TmsError)
async def unavailable(request, exc):
    return JSONResponse({'detail': 'Unable to verify this request with TMS.'}, status_code=502)


@app.get('/health')
def health():
    return {'ok': True}


@app.get('/', include_in_schema=False)
def home():
    return FileResponse(Path(__file__).with_name('index.html'))


@app.get('/preview', include_in_schema=False)
def old():
    return FileResponse(Path(__file__).with_name('preview.html'))


@app.get('/favicon.ico', include_in_schema=False)
def icon():
    return Response(status_code=204)


@app.get('/api/preview')
def preview(reason: str, language: str = 'auto'):
    if reason not in OPENINGS or language not in (*LANGUAGES, 'auto'):
        raise HTTPException(400, 'Choose a listed reason and language.')
    return {'text': greeting(reason, language)}


class Start(BaseModel):
    awb: str = Field(pattern=r'^[A-Za-z0-9_-]{1,80}$')
    tms_api_key: SecretStr = Field(min_length=1, max_length=512)


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1200)


def start(data: Start):
    key = data.tms_api_key.get_secret_value()
    if not re.fullmatch('[!-~]+', key):
        raise HTTPException(400, 'Invalid key format')
    tms = TMS(key)
    event = tms.lookup(data.awb)
    if not event:
        raise HTTPException(404, 'No open NDR for that AWB.')
    shipment = tms.request('/shipments/' + data.awb)
    c = open_case('sandbox', event['reason_code'], event['customer'].get('preferred_language'),
                  event=event, key=key, opted=shipment.get('opted_out') is not False)
    messages = [] if c['status'] == 'stopped' else [{'text': next(e['text'] for e in c['history'] if e['who']=='bot')}]
    return {'conversation_id': c['id'], 'messages': messages}


def get_case(cid, room):
    c = load(cid)
    if not c or c['room'] != room:
        raise HTTPException(404, 'Case not found')
    return c


def message(id: str, data: Message):
    with guard(id):
        c = get_case(id, 'sandbox')
        index = len(c['history'])
        receive(c, data.text)
        return {'messages': [{'text': e['text']} for e in c['history'][index:] if e['who'] == 'bot']}


if os.getenv('ENABLE_EVAL', 'false').lower() == 'true':
    app.post('/api/eval/conversations')(start)
    app.post('/api/eval/conversations/{id}/messages')(message)


def workspace(request):
    token = request.headers.get('x-ops-token', '')
    if token:
        expected = os.getenv('OPS_TOKEN', '')
        if not expected or not secrets.compare_digest(token.encode(), expected.encode()):
            raise HTTPException(401, 'Check your ops token.')
        return 'sandbox'
    room = request.headers.get('x-demo-room', '')
    if not re.fullmatch('[a-f0-9]{32}', room):
        raise HTTPException(403, 'Open the practice page first.')
    return room


@app.post('/api/practice')
def practice(request: Request, reason: str, language: str):
    room = workspace(request)
    if room == 'sandbox':
        raise HTTPException(403, 'Practice is separate from sandbox.')
    preview(reason, language)
    return {'id': open_case(room, reason, language)['id']}


@app.get('/api/desk')
def desk(request: Request):
    room = workspace(request)
    items = [load(uid) for uid in ids(room)]
    contacted = sum(any(e['who'] == 'bot' for e in c['history']) for c in items)
    resolved = [c for c in items if c['status'] == 'resolved']
    fixed = sum(c['outcome'] != 'rto' for c in resolved)
    minutes = [round((c['finished'] - c['created']) / 60, 1) for c in resolved]
    fields = ('id', 'awb', 'reason', 'brand', 'status', 'lang', 'created', 'outcome')
    return dict(cases=[{k: c.get(k) for k in fields} for c in items],
                dates=[str(d) for d in available(datetime.now(IST).date())],
                metrics=[contacted, len(resolved), f'{100 * fixed / contacted:.0f}%' if contacted else '—',
                         f'{median(minutes):g} min' if minutes else '—'])


@app.get('/api/cases/{cid}')
def detail(cid: str, request: Request):
    c = get_case(cid, workspace(request))
    return {k: c[k] for k in ('history', 'status', 'reason', 'awb', 'lang', 'brand')}


@app.post('/api/cases/{cid}/{action}')
def change(cid: str, action: str, data: Message, request: Request):
    room = workspace(request)
    with guard(cid):
        c = get_case(cid, room)
        if action == 'reply':
            receive(c, data.text)
        elif action == 'takeover' and c['status'] in ('open', 'confirm'):
            c.update(status='human', proposal=None)
            add(c, 'system', 'Agent paused · operator joined')
        elif action == 'operator' and c['status'] == 'human':
            if re.search(SAFE, data.text, re.I):
                raise HTTPException(400, 'No refund, discount or free delivery messages.')
            add(c, 'operator', data.text)
        elif action == 'resume' and c['status'] == 'human':
            c.update(status='open', replied=True)
            add(c, 'system', 'Operator returned chat to agent')
        else:
            raise HTTPException(409, 'This action is unavailable.')
        save(c)
        return {'status': c['status']}
