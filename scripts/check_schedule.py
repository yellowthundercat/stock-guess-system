#!/usr/bin/env python3
"""
Task schedule tracker — shows which periodic tasks are due.

Usage:
    python scripts/check_schedule.py           # show status table
    python scripts/check_schedule.py --mark daily
    python scripts/check_schedule.py --mark ai_qualitative ai_cycle
"""

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

SCHEDULE_FILE = Path(__file__).resolve().parent.parent / 'data' / 'task_schedule.json'

STATUS_ICON = {
    'ok':      '✅',
    'soon':    '🔔',
    'due':     '⚠️ ',
    'overdue': '🔴',
}


def load():
    with open(SCHEDULE_FILE) as f:
        return json.load(f)


def save(data):
    with open(SCHEDULE_FILE, 'w') as f:
        json.dump(data, f, indent=2)


def status_of(last_run_str, cadence_days, today):
    if not last_run_str:
        return 'overdue', None
    last = date.fromisoformat(last_run_str)
    next_due = last + timedelta(days=cadence_days)
    days_left = (next_due - today).days
    if days_left < 0:
        s = 'overdue'
    elif days_left == 0:
        s = 'due'
    elif days_left <= max(2, cadence_days // 7):
        s = 'soon'
    else:
        s = 'ok'
    return s, next_due


def show(data):
    today = date.today()
    print(f'\nTask schedule — {today}\n')
    fmt = '{:<18} {:<12} {:<12} {:<10} {}'
    print(fmt.format('Task', 'Last run', 'Next due', 'Status', 'Description'))
    print('-' * 80)

    any_due = False
    for name, t in data['tasks'].items():
        s, next_due = status_of(t.get('last_run'), t['cadence_days'], today)
        icon = STATUS_ICON[s]
        next_str = next_due.isoformat() if next_due else '?'
        auto = ' (auto)' if t.get('auto') else ''
        print(fmt.format(
            name,
            t.get('last_run', '?'),
            next_str,
            f'{icon} {s}',
            t['description'][:45] + auto,
        ))
        if s in ('due', 'overdue') and not t.get('auto'):
            any_due = True

    print()
    if any_due:
        due_tasks = [
            name for name, t in data['tasks'].items()
            if not t.get('auto') and status_of(t.get('last_run'), t['cadence_days'], today)[0] in ('due', 'overdue')
        ]
        print(f'⚠️  Cần chạy: {", ".join(due_tasks)}')
    else:
        print('Tất cả tasks up-to-date.')
    print()


def mark(data, tasks):
    today = date.today().isoformat()
    for name in tasks:
        if name not in data['tasks']:
            print(f'Unknown task: {name}', file=sys.stderr)
            continue
        data['tasks'][name]['last_run'] = today
        print(f'✓ Marked {name} as run on {today}')
    save(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mark', nargs='+', metavar='TASK',
                        help='Mark task(s) as completed today')
    args = parser.parse_args()

    data = load()
    if args.mark:
        mark(data, args.mark)
    else:
        show(data)


if __name__ == '__main__':
    main()
