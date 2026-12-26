import os
import tempfile
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

temporary = tempfile.TemporaryDirectory()
os.environ.update(DATA_DIR=temporary.name, ENABLE_EVAL='true')
from fastapi.testclient import TestClient
from main import app
from storage import load, db
from workflow import receive, open_case, tick
from tms import TMS, TmsError
from agent import available, decide, IST

web = TestClient(app)
reason = 'CUSTOMER_NOT_REACHABLE'


class FlowTests(unittest.TestCase):
    def case(self):
        return open_case('example', reason, 'en')

    def test_no_sunday_and_correction(self):
        c = self.case()
        sat = date(2026, 12, 26)
        reply = decide(c, 'Tomorrow morning', None, sat)
        self.assertIn('2026-12-28', reply)
        self.assertNotIn('2026-12-27', reply)
        self.assertIsNone(c['proposal'])
        decide(c, 'Monday morning', None, sat)
        decide(c, 'No, Monday evening instead', None, sat)
        self.assertEqual(c['proposal'][1]['slot'], 'evening')
        self.assertIsNone(decide(c, 'Yes', None, sat))

    def test_far_date_and_ambiguous_time(self):
        c = self.case()
        for text in ['2027-01-30 evening','2026-12-28 morning or evening','2026-12-28 not morning']:
            decide(c, text, None, date(2026,12,26))
            self.assertIsNone(c['proposal'])

    def test_opt_out(self):
        c = self.case()
        receive(c, 'STOP')
        count = len(c['history'])
        receive(c, 'hello')
        tick(c['id'], c['created']+99999)
        self.assertEqual(load(c['id'])['status'], 'stopped')
        self.assertEqual(len(c['history']), count)

    def test_reject_serviceability_then_correct_pin(self):
        c = self.case()
        receive(c, 'Flat 5, Park Street, near Kids School, PIN 999999')
        self.assertFalse(c['proposal'])
        receive(c, '600017')
        self.assertEqual(c['proposal'][1]['landmark'], 'Kids School')
        self.assertEqual(c['proposal'][1]['pincode'], '600017')
        self.assertNotIn(b'Park Street', db.read_bytes())

    def test_no_unconfirmed_change(self):
        c = self.case()
        receive(c, 'Pay online')
        receive(c, 'yes but can I get a discount?')
        receive(c, 'Yes')
        self.assertNotIn('outcome', c)

    def test_takeover_and_room_isolation(self):
        headers = {'X-Demo-Room': uuid4().hex}
        c = web.post('/api/practice?reason=COD_NOT_READY&language=ta', headers=headers).json()
        path = '/api/cases/' + c['id']
        self.assertEqual(web.get(path, headers={'X-Demo-Room': uuid4().hex}).status_code, 404)
        for act, text in [('takeover','switch'), ('reply','Yes'), ('operator','I can help.')]:
            self.assertEqual(web.post(path+'/'+act, headers=headers, json={'text': text}).status_code, 200)
        row = web.get(path, headers=headers).json()
        self.assertEqual([e['who'] for e in row['history'][-2:]], ['customer','operator'])
        self.assertEqual(web.get('/api/desk', headers=headers).json()['metrics'][0], 1)

    @patch.object(TMS, 'request')
    def test_eval_roundtrip_and_duplicate(self, send):
        awb = 'D' + uuid4().hex
        row = {'customer':{'preferred_language':'hi'},'ndr_id':'FOO','awb':awb,'reason_code':reason}
        send.side_effect = [{'data':[row]}, {'opted_out':False}, {'success':True}]
        path = '/api/eval/conversations'
        reply = web.post(path, json={'awb':awb, 'tms_api_key':'key-example'}).json()
        path += '/' + reply['conversation_id'] + '/messages'
        day = available(datetime.now(IST).date())[1]
        answer = web.post(path,json={'text':str(day)+' shaam'}).json()
        self.assertIn(str(day), answer['messages'][0]['text'])
        self.assertEqual(send.call_count,2)
        web.post(path, json={'text':'Haan sahi hai'})
        self.assertEqual(web.post(path, json={'text':'Haan'}).json()['messages'],[])
        self.assertEqual(send.call_count,3)
        self.assertEqual(send.call_args.args[0], '/shipments/'+awb+'/reattempt')
        self.assertEqual(send.call_args.kwargs['body']['date'],str(day))
        self.assertNotIn(b'key-example', db.read_bytes())

    @patch.object(TMS, 'request')
    def test_retry_from_saved_id(self, send):
        send.side_effect = [TmsError('timeout'), {'ok':True}]
        c = open_case('sandbox', reason, 'en', key='fake')
        receive(c,'Pay online')
        receive(c,'Yes')
        self.assertEqual(load(c['id'])['status'], 'verifying')
        tick(c['id'])
        self.assertEqual(load(c['id'])['status'],'resolved')
        self.assertEqual(send.call_args_list[0],send.call_args_list[1])

    @patch.object(TMS, 'request')
    def test_stop_during_takeover(self, send):
        c = open_case('sandbox', reason, 'en', key='fake')
        receive(c,'human agent')
        receive(c,'STOP')
        self.assertEqual(c['status'], 'stopped')
        self.assertTrue(send.call_args.args[0].endswith('/opt-out'))
        self.assertEqual(send.call_args.kwargs['body'], {})

    def test_no_reply_once(self):
        c = self.case()
        with patch.dict(os.environ, {'REMINDER_SECONDS':'30', 'HANDOFF_SECONDS':'30'}):
            for t in (31, 35, 62, 120):
                tick(c['id'], c['created']+t)
        saved = load(c['id'])
        self.assertEqual(saved['status'], 'human')
        self.assertEqual(sum(e['who']=='bot' for e in saved['history']),2)
