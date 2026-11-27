#!/usr/bin/env python3
"""Plan actions from a saved tracker. Commit saves reminder state without changing the workbook."""
import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import zipfile
import xml.etree.ElementTree as ET
from workbook_schema import normalize_record, english_updates, apply_test_boundary

NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
CHOICES = {'待选择', '申请', '暂缓', '不予考虑', ''}
CONTACT_CHOICES = {'待选择', '联系', '不联系', ''}
SEND_CHOICES = {'待确认', '确认发送', '取消发送', ''}


def sheet_paths(archive):
    rels = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
    targets = {r.attrib['Id']: r.attrib['Target'] for r in rels}
    book = ET.fromstring(archive.read('xl/workbook.xml'))
    for sheet in book.findall('s:sheets/s:sheet', NS):
        target = targets[sheet.attrib['{' + REL + '}id']]
        yield sheet.attrib['name'], target.lstrip('/') if target.startswith('/') else 'xl/' + target


def read_xlsx(path):
    with zipfile.ZipFile(path) as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si', NS):
                shared.append(''.join(n.text or '' for n in si.iterfind('.//s:t', NS)))
        sheets = {}
        for sheet_name, target in sheet_paths(z):
            rows = []
            for row in ET.fromstring(z.read(target)).findall('s:sheetData/s:row', NS):
                cells = {}
                for cell in row.findall('s:c', NS):
                    col = ''.join(c for c in cell.attrib['r'] if c.isalpha())
                    kind = cell.attrib.get('t')
                    value = cell.findtext('s:v', default='', namespaces=NS)
                    if kind == 's':
                        value = shared[int(value)] if value else ''
                    elif kind == 'inlineStr':
                        value = ''.join(n.text or '' for n in cell.iterfind('.//s:t', NS))
                    cells[col] = value
                rows.append((int(row.attrib['r']), cells))
            sheets[sheet_name] = rows
        return sheets


def records(sheets, sheet, key):
    header = None
    result = []
    for rownum, cells in sheets.get(sheet, []):
        if key in cells.values():
            header = cells
            continue
        if header is None:
            continue
        record = {label: cells.get(col, '').strip() for col, label in header.items() if label}
        # Empty formatted rows and formula-only rows are not records.
        meaningful = [v for k, v in record.items() if k not in {'下一步'}]
        if not any(meaningful):
            continue
        if not record.get(key):
            raise ValueError(f'{sheet} 第{rownum}行缺少{key}')
        record['_row'] = rownum
        result.append(record)
    if header is None:
        raise ValueError(f'找不到工作表/标题：{sheet} / {key}')
    ids = [r[key] for r in result]
    if len(ids) != len(set(ids)):
        raise ValueError(f'{sheet} 存在重复{key}，未生成可执行计划')
    return result


def iso(dt):
    return dt.isoformat(timespec='seconds')


def local_deadline(now, zone):
    # Calendar days in chosen zone, including daylight saving changes.
    return now.astimezone(ZoneInfo(zone)) + timedelta(days=3)


def closing_date(value):
    """Input is an Excel 1900-system serial date or ISO calendar date."""
    if value is None or not str(value).strip():
        return None
    try:
        serial = float(value)
    except ValueError:
        try:
            return date.fromisoformat(str(value).strip())
        except ValueError:
            return None
    if not 1 <= serial < 2958466:
        return None
    return date(1899, 12, 30) + timedelta(days=int(serial))


def draft_version(record):
    fields = ['LinkedIn链接', '公开职业邮箱', '渠道', '邮件主题', '草稿正文',
              '计划发送时间', '发送时区', '发送账号', '附件清单']
    raw = json.dumps({k: record.get(k, '') for k in fields}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def plan(jobs, contacts, state, now, zone, renewals=None):
    out = copy.deepcopy(state)
    out.setdefault('jobs', {})
    out.setdefault('contacts', {})
    out.setdefault('pending_cancellations', {})
    actions, updates, application_review = [], [], []
    jobmap = {j['岗位ID']: j for j in jobs}
    renewals = renewals or {}
    for jid in renewals:
        if jid not in jobmap or jobmap[jid].get('岗位选择') != '暂缓':
            raise ValueError(f'只能延长正在暂缓的岗位：{jid}')
    # Validate the complete input before proposing any mutations.
    for job in jobs:
        if job.get('岗位选择', '') not in CHOICES:
            raise ValueError(f"未知岗位选择：{job['岗位ID']}")
        if job.get('再缓3天', '') not in {'', '是'}:
            raise ValueError(f"未知延期选择：{job['岗位ID']}")
    for c in contacts:
        if c.get('是否联系', '') not in CONTACT_CHOICES or c.get('发送选择', '') not in SEND_CHOICES:
            raise ValueError(f"未知联系人选择：{c['联系人ID']}")
        linked = [v.strip() for v in c.get('关联岗位ID', '').split(',') if v.strip()]
        if not linked or any(v not in jobmap for v in linked):
            raise ValueError(f"联系人关联岗位缺失或不存在：{c['联系人ID']}")

    def action(kind, entity, **details):
        item = {'type': kind, 'id': entity, **details}
        if kind.startswith('cancel_'):
            key = f"{kind}:{entity}:{details.get('round', '')}"
            item['idempotency_key'] = key
            out['pending_cancellations'][key] = item
        else:
            actions.append(item)

    def update(sheet, row, field, value):
        updates.append({'sheet': sheet, 'row': row, 'field': field, 'value': value})

    for job in jobs:
        jid = job['岗位ID']
        current = job.get('岗位选择', '') or '待选择'
        prev = out['jobs'].setdefault(jid, {})
        changed = current != prev.get('choice')
        status = job.get('申请进度', '')
        if changed:
            prev['choice'] = current
            prev['observed_at'] = iso(now)
        if current != '暂缓' and prev.get('remind_at'):
            action('cancel_reminder', jid, round=prev.get('defer_round'))
            prev.pop('remind_at', None)
            if '再提醒时间' in job:
                update('岗位清单', job['_row'], '再提醒时间', '')
        if current == '不予考虑':
            if changed:
                action('cancel_pending_job_actions', jid, retain_submitted_history=True)
            continue
        if current == '申请':
            # Apply is application intent. Only chat approval of a concrete batch
            # permits the assistant to fill/submit; this planner never grants it.
            if status in {'已申请', '已关闭'} or prev.get('application_record_source') in {'verified_receipt', 'user_reported'}:
                continue  # Preserve historic applications, including old manual records.
            if status == '待核实':
                action('verify_application_result', jid, never_resubmit_without_verification=True)
                continue
            closes = closing_date(job.get('申请截止日', job.get('截止日')))
            if closes and closes < now.astimezone(ZoneInfo(zone)).date():
                action('review_expired_position', jid, deadline=closes.isoformat(), never_submit_until_reverified=True)
                continue
            application_review.append({'job_id':jid, 'company':job.get('公司',''),
                'role':job.get('岗位',''), 'location':job.get('城市/国家',''),
                'position_url':job.get('岗位链接',''), 'to_confirm':job.get('待确认事项','')})
            if status in {'', '未申请'}:
                update('岗位清单', job['_row'], '申请进度', '待批准')
            continue
        if status in {'已申请', '已关闭'}:
            if prev.get('remind_at'):
                action('cancel_reminder', jid, round=prev.get('defer_round'))
                prev.pop('remind_at', None)
                if '再提醒时间' in job:
                    update('岗位清单', job['_row'], '再提醒时间', '')
            continue
        closes = closing_date(job.get('申请截止日', job.get('截止日')))
        today = now.astimezone(ZoneInfo(zone)).date()
        if closes and closes - timedelta(days=3) <= today <= closes:
            receipt = f"deadline:{jid}:{closes.isoformat()}"
            if prev.get('deadline_notification_receipt') != receipt:
                title = job.get('岗位') or jid
                action('notify_deadline', jid, deadline=closes.isoformat(),
                       at_date=(closes - timedelta(days=3)).isoformat(),
                       text=f"{title}（{jid}）将于 {closes.isoformat()} 截止。",
                       url=job.get('岗位链接', ''), idempotency_key=receipt)
        if current == '暂缓':
            # Latch the re-defer signal until the workbook patch clears it.
            request = renewals.get(jid)
            new_request = request and request not in prev.get('renewal_requests', [])
            again = new_request or (job.get('再缓3天') == '是' and not prev.get('re_defer_latched', False))
            if job.get('再缓3天') != '是':
                prev['re_defer_latched'] = False
            if changed or again or not prev.get('remind_at'):
                if prev.get('remind_at'):
                    action('cancel_reminder', jid, round=prev.get('defer_round'))
                due = local_deadline(now, zone)
                prev['defer_round'] = prev.get('defer_round', 0) + 1
                prev['deferred_at'] = iso(now)
                prev['remind_at'] = iso(due)
                prev['re_defer_latched'] = job.get('再缓3天') == '是'
                if new_request:
                    prev.setdefault('renewal_requests', []).append(request)
                if '暂缓起算' in job:  # Older workbook layouts only.
                    update('岗位清单', job['_row'], '暂缓起算', iso(now))
                if '再提醒时间' in job:
                    update('岗位清单', job['_row'], '再提醒时间', iso(due))
            elif '再提醒时间' in job and not job['再提醒时间']:
                # Recover an interrupted worksheet write without restarting the clock.
                update('岗位清单', job['_row'], '再提醒时间', prev['remind_at'])
            if job.get('再缓3天') == '是':
                update('岗位清单', job['_row'], '再缓3天', '')
            due = datetime.fromisoformat(prev['remind_at'])
            if prev.get('reminded_round') != prev['defer_round']:
                kind = 'remind_now' if due <= now else 'ensure_reminder'
                action(kind, jid, at=iso(due), round=prev['defer_round'],
                       idempotency_key=f"reminder:{jid}:{prev['defer_round']}")

    for c in contacts:
        cid = c['联系人ID']
        choice = c.get('是否联系', '') or '待选择'
        linked = [x.strip() for x in c['关联岗位ID'].split(',') if x.strip()]
        all_declined = all(jobmap[x].get('岗位选择') == '不予考虑' for x in linked)
        prev = out['contacts'].setdefault(cid, {})
        prev['choice'] = choice
        sending = c.get('发送状态', '')
        if sending == '已发送':
            continue
        if choice == '不联系' or all_declined or c.get('发送选择') == '取消发送':
            if sending in {'已排程', '待排程', '发送中', '待核实'}:
                action('cancel_or_verify_pending_message', cid)
            continue
        if choice != '联系':
            continue
        if sending in {'发送中', '待核实'}:
            action('verify_message_result', cid)
            continue
        if not c.get('草稿正文'):
            action('create_draft', cid, linked_jobs=linked, never_send=True)
            continue
        # New workbooks keep attachment identifiers in campaign state.
        draft = {**c, '附件清单': prev.get('attachments_manifest', c.get('附件清单', ''))}
        version = draft_version(draft)
        oldversion = c.get('草稿版本', '')
        if oldversion != version:
            update('联系人', c['_row'], '草稿版本', version)
            update('联系人', c['_row'], '发送选择', '待确认')
            update('联系人', c['_row'], '确认版本', '')
            action('review_draft', cid, version=version)
            if sending == '已排程':
                action('cancel_or_verify_pending_message', cid)
            continue
        if c.get('发送选择') == '确认发送':
            if c.get('确认版本') != version:
                action('capture_reviewed_approval', cid, version=version, never_send=True)
            elif not c.get('计划发送时间') or not c.get('发送时区'):
                action('request_send_time', cid)
            elif sending != '已排程':
                action('approved_message_candidate', cid, version=version,
                       verify_approval_manifest=True, verify_account_and_schedule_capability=True)
    if application_review:
        batch = sorted(application_review, key=lambda item:item['job_id'])
        fingerprint = hashlib.sha256(json.dumps(batch,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]
        action('review_application_batch', 'application-batch', jobs=batch,
               review_fingerprint=fingerprint, requires_chat_approval=True,
               approval_granted=False, verify_cv_and_attachments=True,
               instruction='Present the exact positions and application materials in chat; await explicit approval before filling or submitting. Reuse only an existing approval that still matches this batch and its materials.')
    out['last_sync_at'] = iso(now)
    actions = list(out['pending_cancellations'].values()) + actions
    return {'generated_at': iso(now), 'timezone': zone, 'actions': actions,
            'cell_updates': updates, 'state': out,
            'notice': '规划结果；尚未发送、投递或创建提醒。执行前重读已保存表格。'}


def atomic_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    os.chmod(temp, 0o600)
    os.replace(temp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workbook', required=True)
    p.add_argument('--state', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--timezone', required=True)
    p.add_argument('--now', help='Testing/replay ISO timestamp with timezone')
    p.add_argument('--mode', choices=['test', 'live'], default='test',
                   help='Default: test. Live plans require a separately authorized live campaign.')
    p.add_argument('--renew-defer', action='append', nargs=2, metavar=('JOB_ID','REQUEST_ID'),
                   help='Explicit renewal from a chat decision; reuse its request ID when retrying.')
    p.add_argument('--commit', action='store_true')
    a = p.parse_args()
    try:
        ZoneInfo(a.timezone)
        now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError('--now 必须含时区')
        workbook = Path(a.workbook)
        original = workbook.read_bytes()
        sheets = read_xlsx(io.BytesIO(original))
        english = 'Jobs' in sheets
        jobs = [normalize_record(r) for r in records(sheets, 'Jobs' if english else '岗位清单', 'Job ID' if english else '岗位ID')]
        contacts = [normalize_record(r) for r in records(sheets, 'Contacts' if english else '联系人', 'Contact ID' if english else '联系人ID')]
        state = json.loads(Path(a.state).read_text()) if Path(a.state).exists() else {}
        result = plan(jobs, contacts, state, now, a.timezone, dict(a.renew_defer or []))
        if english:
            result['cell_updates'] = english_updates(result['cell_updates'])
        apply_test_boundary(result, a.mode)
        if a.commit:
            if workbook.read_bytes() != original:
                raise ValueError('工作簿在同步期间有修改，请重新读取后同步。')
            atomic_json(a.state, result['state'])
        result['workbook_sha256'] = hashlib.sha256(workbook.read_bytes() if a.commit else original).hexdigest()
        atomic_json(a.output, result)
        print(json.dumps({'jobs': len(jobs), 'contacts': len(contacts),
                          'planned_actions': len(result['actions']), 'external_actions': 0}, ensure_ascii=False))
    except (ValueError, KeyError, zipfile.BadZipFile) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
