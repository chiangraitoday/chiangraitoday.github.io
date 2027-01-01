"""A short name for the code a page was made from (1 Jan 2027). build.py writes it into the page as D.code; the gate (fresh_gate.py)
compares it with the code it has in front of it, so a push whose own build was lost still goes out with the next timer slot.
It is made from git's own list of files and leaves out what does not change the page: data/ and README.md, the same two the
workflow's push rule ignores. None when git cannot be asked; the gate then goes by its other rules."""
import hashlib, os, subprocess
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def code_id():
    try:
        out = subprocess.run(['git', 'ls-tree', '-r', '--full-tree', 'HEAD'], cwd=ROOT, capture_output=True, text=True, timeout=20, check=True).stdout
    except Exception:
        return None
    rows = [r for r in out.splitlines() if not r.split('\t', 1)[-1].startswith('data/') and r.split('\t', 1)[-1] != 'README.md']
    return hashlib.sha1('\n'.join(rows).encode()).hexdigest()[:10] if rows else None
