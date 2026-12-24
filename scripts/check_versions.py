"""Check that the contract version is the same everywhere and has a changelog section.

Usage: python3 -I scripts/check_versions.py                  check
       python3 -I scripts/check_versions.py --print-version  print the version, for example 0.1.0
       python3 -I scripts/check_versions.py --print-notes    print the changelog section of that version

Exits 1 and lists every problem.
"""
import json
import re
import sys
from pathlib import Path

import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
MAIN_CONTRACT = 'openapi/openapi.yaml'
OTHER_CONTRACTS = ('asyncapi/asyncapi.yaml', 'dist/openapi.yaml', 'dist/asyncapi.yaml')
VERSION_PATTERN = re.compile(r'^\d+\.\d+\.\d+$')
SECTION_PATTERN = re.compile(r'^## \[(?P<name>[^\]]+)\](?: - (?P<date>\d{4}-\d{2}-\d{2}))?$', re.MULTILINE)


def read_contract_version(relative_path):
    return str(yaml.safe_load((REPOSITORY_ROOT / relative_path).read_text(encoding='utf-8'))['info']['version'])


def read_changelog_sections():
    changelog_text = (REPOSITORY_ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    section_items = list(SECTION_PATTERN.finditer(changelog_text))
    section_ends = [section_item.start() for section_item in section_items[1:]] + [len(changelog_text)]
    return [
        (section_item['name'], section_item['date'], changelog_text[section_item.end():section_end].strip())
        for section_item, section_end in zip(section_items, section_ends)
    ]


def make_version_key(version_text):
    return tuple(int(number_text) for number_text in version_text.split('.'))


def check_changelog(contract_version, problem_items):
    changelog_sections = read_changelog_sections()
    if not changelog_sections or changelog_sections[0][0] != 'Unreleased':
        problem_items.append('CHANGELOG.md must start with an "## [Unreleased]" section')
    released_sections = [section_item for section_item in changelog_sections if section_item[0] != 'Unreleased']
    released_versions = [section_name for section_name, _, _ in released_sections]

    for section_name, section_date, section_text in released_sections:
        if not VERSION_PATTERN.match(section_name) or not section_date:
            problem_items.append(f'CHANGELOG.md section "{section_name}" must look like "## [1.2.0] - 2027-01-31"')
            return
        if not section_text:
            problem_items.append(f'CHANGELOG.md section "{section_name}" is empty')
    if released_versions != sorted(set(released_versions), key=make_version_key, reverse=True):
        problem_items.append('CHANGELOG.md versions must be unique, newest first')
    if not released_versions or released_versions[0] != contract_version:
        problem_items.append(f'the newest version in CHANGELOG.md must be {contract_version}, the version in {MAIN_CONTRACT}')


def run_all_checks():
    problem_items = []
    contract_version = read_contract_version(MAIN_CONTRACT)
    if not VERSION_PATTERN.match(contract_version):
        return [f'{MAIN_CONTRACT} has version {contract_version}, which is not like 1.2.0']
    for relative_path in OTHER_CONTRACTS:
        if read_contract_version(relative_path) != contract_version:
            problem_items.append(f'{relative_path} has version {read_contract_version(relative_path)}, {MAIN_CONTRACT} has {contract_version}')
    package_version = json.loads((REPOSITORY_ROOT / 'package.json').read_text(encoding='utf-8'))['version']
    if package_version != contract_version:
        problem_items.append(f'package.json has version {package_version}, {MAIN_CONTRACT} has {contract_version}')
    check_changelog(contract_version, problem_items)
    return problem_items


if __name__ == '__main__':
    found_problems = run_all_checks()
    if found_problems:
        print('\n'.join(found_problems), file=sys.stderr)
        print(f'{len(found_problems)} problem(s) in the versions', file=sys.stderr)
        sys.exit(1)
    current_version = read_contract_version(MAIN_CONTRACT)
    if '--print-version' in sys.argv:
        print(current_version)
    elif '--print-notes' in sys.argv:
        print(next(section_text for section_name, _, section_text in read_changelog_sections() if section_name == current_version))
    else:
        print(f'version {current_version} is the same everywhere')
