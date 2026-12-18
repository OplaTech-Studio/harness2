#!/usr/bin/env python3
"""Eval runner for kode harness tasks.

Copies a task repo to a temp dir, runs an agent command inside it with the
ticket text, then grades with the task's grade.sh. Appends one JSON line per
task to the results file.

Examples:
  python3 run.py --mock auto-glob-no-match          # skip agent, grade buggy state (should fail)
  python3 run.py --all                              # all tasks in tasks.txt
  python3 run.py --heldout --all                    # held-out set
  python3 run.py --agent-cmd 'kode -p {ticket}' auto-glob-no-match
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))

def load_list(name):
    p = os.path.join(EVAL_DIR, name)
    return [l.strip() for l in open(p) if l.strip()] if os.path.exists(p) else []

def run_task(slug, heldout, agent_cmd, mock, timeout, results_path):
    base = os.path.join(EVAL_DIR, 'heldout' if heldout else 'tasks', slug)
    if not os.path.isdir(base):
        # allow slug from either set
        for sub in ('tasks', 'heldout'):
            cand = os.path.join(EVAL_DIR, sub, slug)
            if os.path.isdir(cand):
                base, heldout = cand, sub == 'heldout'
                break
    ticket = open(os.path.join(base, 'ticket.md')).read()
    tmp = tempfile.mkdtemp(prefix=f'eval-{slug}-', dir=os.path.expanduser('~/workspace/.kode-try/tmp'))
    work = os.path.join(tmp, 'task')
    shutil.copytree(base, work)
    start = time.time()
    agent_exit, agent_timed_out = None, False
    if not mock:
        cmd = agent_cmd.replace('{ticket}', ticket) if '{ticket}' in agent_cmd else agent_cmd
        try:
            r = subprocess.run(cmd, shell=True, cwd=os.path.join(work, 'repo'),
                               capture_output=True, text=True, timeout=timeout,
                               input=ticket if '{ticket}' not in agent_cmd else None)
            agent_exit = r.returncode
        except subprocess.TimeoutExpired:
            agent_timed_out = True
    grade = subprocess.run(['./grade.sh'], cwd=work, capture_output=True, text=True, timeout=600)
    rec = {
        'slug': slug, 'heldout': heldout, 'mock': mock,
        'pass': grade.returncode == 0,
        'grade_exit': grade.returncode,
        'agent_exit': agent_exit, 'agent_timed_out': agent_timed_out,
        'duration_s': round(time.time() - start, 1),
        'ts': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    }
    with open(results_path, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(rec))
    return rec

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slugs', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--heldout', action='store_true', help='use held-out set with --all')
    ap.add_argument('--mock', action='store_true', help='skip agent; grade buggy state (should fail)')
    ap.add_argument('--agent-cmd', default='kode -p {ticket}',
                    help='agent command run in repo copy; {ticket} replaced by ticket text, else ticket goes to stdin')
    ap.add_argument('--timeout', type=int, default=900, help='agent timeout seconds per task')
    ap.add_argument('--results', default=os.path.join(EVAL_DIR, 'results.jsonl'))
    a = ap.parse_args()
    slugs = a.slugs
    if a.all:
        slugs = load_list('heldout.txt' if a.heldout else 'tasks.txt')
    if not slugs:
        ap.error('give task slugs or --all')
    recs = [run_task(s, a.heldout, a.agent_cmd, a.mock, a.timeout, a.results) for s in slugs]
    passed = sum(r['pass'] for r in recs)
    print(f'{passed}/{len(recs)} passed', file=sys.stderr)

if __name__ == '__main__':
    main()
