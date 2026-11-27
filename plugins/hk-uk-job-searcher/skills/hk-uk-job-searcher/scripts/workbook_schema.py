"""Adapt English workbooks to the stable internal planner, preserving free text."""
import json
from pathlib import Path

SCHEMA = json.loads(Path(__file__).with_suffix('.json').read_text())
LABELS = SCHEMA['labels']
REVERSE = {value: key for key, value in LABELS.items()}
REVERSE['Job URL'] = '岗位链接'  # Read existing campaigns; new exports use Position URL.


def normalize_record(record):
    result = {REVERSE.get(key, key): value for key, value in record.items()}
    for field in SCHEMA['enum_fields']:
        if field in result:
            result[field] = REVERSE.get(result[field], result[field])
    # Job-only migration: Contacts retain their independent Undecided option.
    if '岗位选择' in result and result['岗位选择'] in {'待选择', ''}:
        result['岗位选择'] = '暂缓'
    return result


def english_updates(updates):
    return [{**item, 'sheet': LABELS.get(item['sheet'], item['sheet']),
             'field': LABELS.get(item['field'], item['field']),
             'value': LABELS.get(item['value'], item['value'])
             if item['field'] in SCHEMA['enum_fields'] else item['value']}
            for item in updates]


def apply_test_boundary(result, mode):
    result['mode'] = mode
    result['external_actions_allowed'] = mode == 'live'
    if mode == 'test':
        for action in result['actions']:
            action['simulation_only'] = True
            action['never_execute_externally'] = True
        result['notice'] = 'Test plan only. Real source data; no messages, account drafts, applications or automations.'
        for job in result.get('state', {}).get('jobs', {}).values():
            if job.get('application_record_source') == 'user_reported':
                job['application_record_is_simulated'] = True
    return result
