"""The newest saved list of posts, straight from GitHub (25 Dec 2026, Fable review). A run that was asked for while another one was posting starts from the
older commit, so its own copy of data/page_posts.json or data/smoke_post.json can miss a post that is already out. Both posters read the newest copy here first.
Outside GitHub Actions the local file is used. Raises when GitHub cannot be read: the caller then waits for the next build, because a late post is better than a double one."""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))


def _git(*a): return subprocess.run(['git', *a], cwd=os.path.join(HERE, '..'), capture_output=True, text=True, timeout=60)


def merge(a, b):
    """Every post in either list, once each, oldest first."""
    seen = {p.get('id') or p.get('t'): p for p in (a.get('posts') or []) + (b.get('posts') or [])}
    return {**a, 'posts': sorted(seen.values(), key=lambda p: p['t'])}


def with_newest(local, name, git=_git, on=None):
    if not (os.environ.get('GITHUB_ACTIONS') == 'true' if on is None else on): return local
    # no --depth here: it would cut the history and break the 'pull --rebase' that saves the logs at the end of the run
    if git('fetch', '-q', 'origin', 'main').returncode: raise RuntimeError('GitHub not readable')
    if not git('ls-tree', '--name-only', 'FETCH_HEAD', f'data/{name}').stdout.strip(): return local      # never saved yet
    r = git('show', f'FETCH_HEAD:data/{name}')
    if r.returncode: raise RuntimeError('saved list not readable')
    return merge(local, json.loads(r.stdout))
