"""Plan sep-003 C: the grader moved to runner/py/ and keeps its routing. From py4kids'
tests/test_ci_scope.py, without the stages that this repository does not have.
Under a name of its own: tools/aio/tests has a test_ci_scope.py, and one pytest run cannot take both."""

import subprocess

import pytest

from tools import ci_scope
from tools.aio import ci_scope as aio_scope


def _git(repo, *args):
    subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True,
                   env={'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't',
                        'GIT_COMMITTER_EMAIL': 't@t', 'HOME': str(repo), 'PATH': '/usr/bin:/bin'})


# One changed file -> what it asks for. By tools/aio/ci_scope.py, which ci-local.sh runs: the AI books'
# editions (step 5) and their notebooks (step 3). By tools/ci_scope.py, the shared tool that no step of
# this repository's gate calls: a Python book's editions and the site.
STAGES = {
    'runner/py/case_program.py': ('full', 'full', True, True),
    'tools/aio/case_program.py': ('full', 'full', True, True),  # its place before, now the loading file
    'tools/aio/parity_audit.py': ('full', 'full', True, True),
    'tools/aio/tests/test_case_program.py': ('none', 'full', True, True),
    'runner/test/fixtures/case_program_vectors.json': ('none', 'none', False, True),  # step 2 always reads it
    'runner/py/harness.py': ('full', 'full', False, True),
    'docs/d.md': ('none', 'none', False, False),
}


@pytest.fixture
def staged_repo(tmp_path):
    """A Python book and an aio book on the site, and every file of the table."""
    (tmp_path / 'books.yaml').write_text(
        'books:\n- {id: alpha, root: alpha, site: true}\n'
        '- {id: beta, root: beta, site: true, content_model: aio}\n', encoding='utf-8')
    for path in STAGES:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text('x\n', encoding='utf-8')
    _git(tmp_path, 'init', '-q', '-b', 'main')
    _git(tmp_path, 'add', '.')
    _git(tmp_path, 'commit', '-q', '-m', 'base')
    _git(tmp_path, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
    _git(tmp_path, 'checkout', '-q', '-b', 'feature')
    return tmp_path


def stages(repo):
    changed, base = aio_scope.change_set(repo)
    assert base is not None
    editions = aio_scope.route_books([aio_scope.BookInfo('beta', 'beta', (), ())], changed)
    notebooks = aio_scope.route_exec([('beta', 'beta')], changed)
    return (editions['beta'].mode, notebooks['beta'].mode,
            ci_scope.scope(repo, 'alpha')[0], ci_scope.site_scope(repo)[0])


def change(repo, path, how):
    if how == 'untracked':  # the base does not have it
        _git(repo, 'rm', '-q', path)
        _git(repo, 'commit', '-q', '-m', 'without')
        _git(repo, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text('y\n', encoding='utf-8')
    if how == 'committed':
        _git(repo, 'commit', '-q', '-am', 'change')


HOW = ['committed', 'uncommitted', 'untracked']


@pytest.mark.parametrize('how', HOW)
@pytest.mark.parametrize('path', STAGES)
def test_one_changed_file_asks_for_its_stages(staged_repo, path, how):
    assert stages(staged_repo) == ('none', 'none', False, False)
    change(staged_repo, path, how)
    assert stages(staged_repo) == STAGES[path]


@pytest.mark.parametrize('how', HOW)
@pytest.mark.parametrize('module, name, line, stage', [
    (aio_scope, 'GLOBAL_PREFIXES', 'runner/py/', 0),
    (aio_scope, 'EXEC_GLOBAL_PREFIXES', 'runner/py/', 1),
    (ci_scope, 'SHARED_FILES', 'runner/py/case_program.py', 2),
    (ci_scope, 'SITE_DIRS', 'runner/', 3),
], ids=['aio editions', 'aio notebooks', 'editions', 'site'])
def test_without_its_line_the_graders_stage_is_missed(staged_repo, monkeypatch, module, name, line, stage, how):
    """Each line is what routes its stage: the table above fails at that place without it."""
    change(staged_repo, 'runner/py/case_program.py', how)
    lines = getattr(module, name)
    assert line in lines
    monkeypatch.setattr(module, name, tuple(one for one in lines if one != line))
    wrong = [number for number, (found, wanted) in enumerate(
        zip(stages(staged_repo), STAGES['runner/py/case_program.py'], strict=True)) if found != wanted]
    assert wrong == [stage]
