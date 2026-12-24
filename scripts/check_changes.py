"""Compare the bundled contracts with another branch: changelog entry and breaking changes.

Usage: python3 -I scripts/check_changes.py [base]   base is a git ref, default origin/main

- A changed file in dist/ needs a changed CHANGELOG.md.
- A breaking change in the REST contract (found by oasdiff) needs BREAKING_CHANGE_ALLOWED=true,
  which CI sets from the "breaking-change" label, and a new major version. While the version
  is 0.x, a new minor version is enough.

oasdiff reads only OpenAPI, so breaking changes in the realtime contract are for the reviewer.
Needs Docker. Exits 1 and says what is missing.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
OASDIFF_IMAGE = 'tufin/oasdiff:v1.46.0'
# New enum values are allowed within a version (api-naming.md, section 7).
LEVELS_FILE = 'scripts/oasdiff-levels.txt'
REST_CONTRACT = 'dist/openapi.yaml'
BUNDLED_CONTRACTS = (REST_CONTRACT, 'dist/asyncapi.yaml')
CHANGELOG_FILE = 'CHANGELOG.md'
OASDIFF_BREAKING_EXIT = 1


def run_git(*git_arguments):
    return subprocess.run(['git', '-C', str(REPOSITORY_ROOT), *git_arguments], capture_output=True, text=True)


def read_base_file(base_commit, relative_path):
    """Return the file as it was where this branch started, or None when it did not exist."""
    git_result = run_git('show', f'{base_commit}:{relative_path}')
    return git_result.stdout if git_result.returncode == 0 else None


def find_base_commit(base_ref):
    git_result = run_git('merge-base', base_ref, 'HEAD')
    if git_result.returncode != 0:
        sys.exit(f'Cannot find where this branch left {base_ref}: {git_result.stderr.strip()}')
    return git_result.stdout.strip()


def read_current_file(relative_path):
    return (REPOSITORY_ROOT / relative_path).read_text(encoding='utf-8')


def read_version_numbers(contract_text):
    version_text = str(yaml.safe_load(contract_text)['info']['version'])
    return tuple(int(number_text) for number_text in version_text.split('.'))


def is_breaking_version(base_version, current_version):
    """A new major version, or a new minor version while the major is 0."""
    if base_version[0] == 0 and current_version[0] == 0:
        return current_version[1] > base_version[1]
    return current_version[0] > base_version[0]


def find_breaking_changes(base_text):
    with tempfile.TemporaryDirectory() as compare_folder:
        os.chmod(compare_folder, 0o755)
        for file_name, file_text in (
            ('base.yaml', base_text), ('current.yaml', read_current_file(REST_CONTRACT)), ('levels.txt', read_current_file(LEVELS_FILE)),
        ):
            compare_path = Path(compare_folder) / file_name
            compare_path.write_text(file_text, encoding='utf-8')
            compare_path.chmod(0o644)
        diff_result = subprocess.run(
            ['docker', 'run', '--rm', '--network', 'none', '--volume', f'{compare_folder}:/compare:ro', OASDIFF_IMAGE,
             'breaking', '/compare/base.yaml', '/compare/current.yaml',
             # Without merging, a field that moves in or out of an allOf is judged wrongly.
             '--flatten-allof',
             # Warnings fail too: oasdiff only warns about a removed or renamed request field.
             '--fail-on', 'WARN', '--severity-levels', '/compare/levels.txt'],
            capture_output=True, text=True,
        )
    if diff_result.returncode == 0:
        return None
    if diff_result.returncode != OASDIFF_BREAKING_EXIT or not diff_result.stdout.strip():
        sys.exit(f'oasdiff did not run: {diff_result.stdout}{diff_result.stderr}')
    return diff_result.stdout.strip()


def check_breaking_changes(base_text, problem_items):
    breaking_changes = find_breaking_changes(base_text)
    if breaking_changes is None:
        print('No breaking changes in the REST contract')
        return
    print(breaking_changes)
    if os.environ.get('BREAKING_CHANGE_ALLOWED') != 'true':
        problem_items.append('Breaking change: make it additive (api-naming.md, section 11), or add the label "breaking-change"')
    if not is_breaking_version(read_version_numbers(base_text), read_version_numbers(read_current_file(REST_CONTRACT))):
        problem_items.append('Breaking change: raise the major version (the minor version while it is 0.x)')


def run_all_checks(base_ref):
    base_commit = find_base_commit(base_ref)
    problem_items = []
    changed_contracts = [
        relative_path for relative_path in BUNDLED_CONTRACTS
        if read_base_file(base_commit, relative_path) != read_current_file(relative_path)
    ]
    if not changed_contracts:
        print('The contracts did not change')
        return problem_items
    if read_base_file(base_commit, CHANGELOG_FILE) == read_current_file(CHANGELOG_FILE):
        problem_items.append(f'{", ".join(changed_contracts)} changed: say what under "## [Unreleased]" in {CHANGELOG_FILE}')
    base_text = read_base_file(base_commit, REST_CONTRACT)
    if REST_CONTRACT in changed_contracts and base_text is not None:
        check_breaking_changes(base_text, problem_items)
    return problem_items


if __name__ == '__main__':
    found_problems = run_all_checks(sys.argv[1] if len(sys.argv) > 1 else 'origin/main')
    for problem_text in found_problems:
        print(problem_text)
    print(f'{len(found_problems)} problem(s) in the changes')
    sys.exit(1 if found_problems else 0)
