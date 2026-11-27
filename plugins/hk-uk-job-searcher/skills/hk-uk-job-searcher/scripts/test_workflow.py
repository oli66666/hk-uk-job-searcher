"""Offline invariants: no network, account access, messages or applications."""
import unittest
import tempfile
import subprocess
import sys
import json
from pathlib import Path
from datetime import datetime
from sync_tracker import plan, draft_version, read_xlsx
from workbook_schema import normalize_record, english_updates, apply_test_boundary


def job(choice='暂缓', status='未申请'):
    return {'岗位ID':'J1','岗位选择':choice,'申请进度':status,'_row':7}


def contact(**kwargs):
    return {'联系人ID':'C1','关联岗位ID':'J1','是否联系':'联系','发送选择':'待确认',
            '草稿正文':'I am interested in the role.','_row':7,**kwargs}


class WorkflowTests(unittest.TestCase):
    def test_commit_keeps_workbook_unchanged_without_reminder_sheet(self):
        scripts=Path(__file__).resolve().parent
        template=scripts.parent/'assets/hk-uk-job-tracker.xlsx'
        original=template.read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); book=root/'tracker.xlsx'; book.write_bytes(original)
            subprocess.run([sys.executable,str(scripts/'sync_tracker.py'),'--workbook',str(book),'--state',str(root/'state.json'),'--output',str(root/'plan.json'),'--timezone','Asia/Hong_Kong','--mode','test','--now','2026-11-24T10:00:00+08:00','--commit'],check=True,capture_output=True)
            self.assertEqual(book.read_bytes(),original)
            self.assertEqual(set(read_xlsx(book)),{'Jobs','Contacts','Settings'})
            self.assertFalse(json.loads((root/'plan.json').read_text())['external_actions_allowed'])
        j=job()
        now=datetime.fromisoformat('2026-11-24T10:00:00+08:00')
        initial=plan([j],[],{},now,'Asia/Hong_Kong')
        self.assertEqual(initial['state']['jobs']['J1']['remind_at'],'2026-11-27T10:00:00+08:00')
        restored=json.loads(json.dumps(initial['state']))
        due=plan([j],[],restored,datetime.fromisoformat('2026-11-27T10:00:00+08:00'),'Asia/Hong_Kong')
        self.assertIn('remind_now',[a['type'] for a in due['actions']])

    def test_position_url_and_legacy_header(self):
        for heading in ['Position URL', 'Job URL']:
            self.assertEqual(normalize_record({heading:'https://example.org/role'})['岗位链接'], 'https://example.org/role')
        self.assertEqual(english_updates([{'sheet':'岗位清单','row':7,'field':'岗位链接','value':'https://example.org/role'}])[0]['field'], 'Position URL')

    def test_english_decisions_and_free_text(self):
        now = datetime.fromisoformat('2026-11-24T10:00:00+08:00')
        for choice, expected in [('Defer', 'ensure_reminder'), ('Decline', 'cancel_pending_job_actions')]:
            row = normalize_record({'Job ID':'J1', 'Job Decision':choice, 'Application Status':'Not applied', 'Role':'Contact', '_row':7})
            self.assertEqual(row['岗位'], 'Contact')  # A title is not a decision.
            self.assertEqual(plan([row], [], {}, now, 'Asia/Hong_Kong')['actions'][0]['type'], expected)
        c = normalize_record({'Contact ID':'C1','Linked Job IDs':'J1','Contact Decision':'Contact','Send Decision':'Confirm send','Draft Body':'Contact','Draft Version':'old','Approved Version':'old','_row':7})
        self.assertEqual(c['草稿正文'], 'Contact')
        result = plan([job('待选择')], [c], {}, now, 'Asia/Hong_Kong')
        updates = english_updates(result['cell_updates'])
        self.assertIn({'sheet':'Contacts','row':7,'field':'Send Decision','value':'To confirm'}, updates)
        test = apply_test_boundary(result, 'test')
        self.assertFalse(test['external_actions_allowed'])
        self.assertTrue(all(a['never_execute_externally'] for a in test['actions']))

    def test_english_template_contract(self):
        import re
        sheets = read_xlsx(Path(__file__).resolve().parents[1] / 'assets/hk-uk-job-tracker.xlsx')
        self.assertEqual(set(sheets), {'Jobs','Contacts','Settings'})
        for rows in sheets.values():
            for _, cells in rows:
                self.assertFalse(any(re.search('[\u4e00-\u9fff]', value) for value in cells.values()))

    def test_deadline_window_and_receipt(self):
        j = job('待选择')
        j['申请截止日'] = '2026-11-26'
        def check(day, state=None):
            now = datetime.fromisoformat(f'2026-11-{day}T10:00:00+08:00')
            return plan([j], [], state or {}, now, 'Asia/Hong_Kong')
        self.assertEqual(check(22)['actions'], [])
        result = check(23)
        action, = result['actions']
        self.assertEqual(action['type'], 'notify_deadline')
        self.assertEqual(action['at_date'], '2026-11-23')
        state = result['state']
        state['jobs']['J1']['deadline_notification_receipt'] = action['idempotency_key']
        self.assertEqual(check(24, state)['actions'], [])
        self.assertEqual(check(26)['actions'][0]['type'], 'notify_deadline')
        self.assertEqual(check(27)['actions'], [])
        j['申请截止日'] = '2026-11-27'
        self.assertEqual(check(24, state)['actions'][0]['type'], 'notify_deadline')
        j['申请截止日'] = '待确认'
        self.assertEqual(check(24)['actions'], [])

    def test_deadline_serial_is_independent_of_defer(self):
        from datetime import date
        j = job()
        j['截止日'] = str((date(2026, 11, 26) - date(1899, 12, 30)).days)
        j['再提醒时间'] = ''  # Previous layout.
        now = datetime.fromisoformat('2026-11-23T09:00:00+08:00')
        p = plan([j], [], {}, now, 'Asia/Hong_Kong')
        self.assertEqual({a['type'] for a in p['actions']}, {'notify_deadline','ensure_reminder'})
        self.assertEqual([x['field'] for x in p['cell_updates']], ['再提醒时间'])
        for choice, status in [('不予考虑', '未申请'),('申请', '已申请'),('待选择', '已关闭')]:
            j.update(岗位选择=choice, 申请进度=status)
            actions = plan([j], [], {}, now, 'Asia/Hong_Kong')['actions']
            self.assertNotIn('notify_deadline', [a['type'] for a in actions])

    def test_chat_redefer_replay_is_idempotent(self):
        j = job()
        now = datetime.fromisoformat('2026-11-23T09:00:00+08:00')
        initial = plan([j], [], {}, now, 'Asia/Hong_Kong')
        later = datetime.fromisoformat('2026-11-26T09:00:00+08:00')
        extended = plan([j], [], initial['state'], later, 'Asia/Hong_Kong', {'J1':'test-choice-2'})
        replay = plan([j], [], extended['state'], later, 'Asia/Hong_Kong', {'J1':'test-choice-2'})
        self.assertEqual(replay['state']['jobs']['J1']['defer_round'], 2)
        self.assertEqual(replay['state']['jobs']['J1']['remind_at'], '2026-11-29T09:00:00+08:00')

    def test_three_calendar_days_across_dst(self):
        p=plan([job()],[],{},datetime.fromisoformat('2027-03-26T09:00:00+00:00'),'Europe/London')
        self.assertEqual(p['state']['jobs']['J1']['remind_at'],'2027-03-29T09:00:00+01:00')

    def test_poll_does_not_reset_deadline(self):
        p=plan([job()],[],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')
        q=plan([job()],[],p['state'],datetime.fromisoformat('2026-11-24T11:00:00+08:00'),'Asia/Hong_Kong')
        self.assertEqual(q['state']['jobs']['J1']['remind_at'],'2026-11-26T09:00:00+08:00')
        self.assertEqual(q['state']['jobs']['J1']['defer_round'],1)

    def test_remind_once_after_acknowledgement(self):
        p=plan([job()],[],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')
        q=plan([job()],[],p['state'],datetime.fromisoformat('2026-11-27T09:00:00+08:00'),'Asia/Hong_Kong')
        self.assertEqual(q['actions'][0]['type'],'remind_now')
        q['state']['jobs']['J1']['reminded_round']=1
        r=plan([job()],[],q['state'],datetime.fromisoformat('2026-11-28T09:00:00+08:00'),'Asia/Hong_Kong')
        self.assertEqual(r['actions'],[])

    def test_redefer_is_latched_until_input_cleared(self):
        now=datetime.fromisoformat('2026-11-23T09:00:00+08:00')
        j=job(); p=plan([j],[],{},now,'Asia/Hong_Kong')
        j['再缓3天']='是'
        q=plan([j],[],p['state'],now,'Asia/Hong_Kong')
        r=plan([j],[],q['state'],now,'Asia/Hong_Kong')
        self.assertEqual(r['state']['jobs']['J1']['defer_round'],2)

    def test_submission_and_unknown_result_not_retried(self):
        now=datetime.fromisoformat('2026-11-23T09:00:00+08:00')
        for status in ['已申请', '已关闭']:
            result = plan([job('申请',status)],[],{},now,'Asia/Hong_Kong')
            self.assertEqual(result['actions'], [])
            self.assertEqual(result['cell_updates'], [])
        uncertain=plan([job('申请','待核实')],[],{},now,'Asia/Hong_Kong')
        self.assertEqual([a['type'] for a in uncertain['actions']],['verify_application_result'])
        self.assertEqual(uncertain['cell_updates'],[])
        state = {'jobs': {'J1': {'choice':'申请', 'application_record_source':'verified_receipt', 'application_recorded_at':'original'}}}
        result = plan([job('申请','已申请')],[],state,now,'Asia/Hong_Kong')
        self.assertEqual(result['state']['jobs']['J1']['application_record_source'], 'verified_receipt')
        self.assertEqual(result['state']['jobs']['J1']['application_recorded_at'], 'original')

    def test_apply_requests_batch_approval_without_contact(self):
        c=contact(是否联系='不联系')
        p=plan([job('申请')],[c],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')
        self.assertEqual([a['type'] for a in p['actions']], ['review_application_batch'])
        self.assertEqual(english_updates(p['cell_updates']), [{'sheet':'Jobs','row':7,'field':'Application Status','value':'Awaiting approval'}])
        self.assertNotIn('application_record_source',p['state']['jobs']['J1'])
        self.assertFalse(p['actions'][0]['approval_granted'])
        simulated = apply_test_boundary(p, 'test')
        self.assertTrue(simulated['actions'][0]['never_execute_externally'])
        self.assertFalse(simulated['external_actions_allowed'])

    def test_mixed_decisions_batch_and_changed_url(self):
        now=datetime.fromisoformat('2026-11-24T10:00:00+08:00')
        rows=[dict(job('申请'),岗位ID='J1',公司='Employer A',岗位='HR Assistant',岗位链接='https://example.org/one'),
              dict(job('不予考虑'),岗位ID='J2',_row=8),dict(job(),岗位ID='J3',_row=9),
              dict(job('申请'),岗位ID='J4',公司='Employer B',岗位='HR Coordinator',岗位链接='https://example.org/four',_row=10)]
        p=plan(rows,[],{},now,'Asia/Hong_Kong')
        batch=next(a for a in p['actions'] if a['type']=='review_application_batch')
        self.assertEqual([j['job_id'] for j in batch['jobs']],['J1','J4'])
        self.assertEqual(batch['jobs'][0]['company'],'Employer A')
        self.assertTrue(batch['requires_chat_approval'])
        self.assertFalse(batch['approval_granted'])
        rows[0]['岗位链接']='https://example.org/changed'
        q=plan(rows,[],p['state'],now,'Asia/Hong_Kong')
        revised=next(a for a in q['actions'] if a['type']=='review_application_batch')
        self.assertNotEqual(batch['review_fingerprint'],revised['review_fingerprint'])
        rows[0]['岗位选择']='暂缓'
        q=plan(rows,[],q['state'],now,'Asia/Hong_Kong')
        self.assertEqual([j['job_id'] for a in q['actions'] if a['type']=='review_application_batch' for j in a['jobs']],['J4'])

    def test_expired_and_legacy_manual_applications_are_not_queued(self):
        now=datetime.fromisoformat('2026-11-24T10:00:00+08:00')
        expired=dict(job('申请'),申请截止日='2026-11-23')
        result=plan([expired],[],{},now,'Asia/Hong_Kong')
        self.assertEqual([a['type'] for a in result['actions']],['review_expired_position'])
        state={'jobs':{'J1':{'choice':'申请','application_record_source':'user_reported'}}}
        result=plan([job('申请')],[],state,now,'Asia/Hong_Kong')
        self.assertEqual(result['actions'],[])
        self.assertEqual(result['cell_updates'],[])

    def test_legacy_choices_and_unknown_deadline(self):
        from sync_tracker import closing_date
        self.assertEqual(normalize_record({'Job Decision':'Undecided'})['岗位选择'], '暂缓')
        self.assertEqual(normalize_record({'Contact Decision':'Undecided'})['是否联系'], '待选择')
        self.assertIsNone(closing_date('No deadline specified'))

    def test_draft_change_invalidates_approval(self):
        c=contact(发送选择='确认发送',草稿版本='old',确认版本='old',发送状态='已排程')
        p=plan([job('待选择')],[c],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')
        self.assertIn('review_draft',[a['type'] for a in p['actions']])
        self.assertIn('cancel_or_verify_pending_message',[a['type'] for a in p['actions']])
        self.assertNotIn('approved_message_candidate',[a['type'] for a in p['actions']])

    def test_contact_selection_never_sends(self):
        c=contact(); c['草稿版本']=draft_version(c)
        p=plan([job('待选择')],[c],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')
        self.assertEqual(p['actions'],[])

    def test_unknown_link_stops_plan(self):
        with self.assertRaises(ValueError):
            plan([job()],[contact(关联岗位ID='MISSING')],{},datetime.fromisoformat('2026-11-23T09:00:00+08:00'),'Asia/Hong_Kong')

    def test_cancel_survives_until_external_ack(self):
        now=datetime.fromisoformat('2026-11-23T09:00:00+08:00')
        p=plan([job()],[],{},now,'Asia/Hong_Kong')
        q=plan([job('申请')],[],p['state'],now,'Asia/Hong_Kong')
        r=plan([job('申请')],[],q['state'],now,'Asia/Hong_Kong')
        self.assertIn('cancel_reminder',[a['type'] for a in r['actions']])


if __name__=='__main__':
    unittest.main()
