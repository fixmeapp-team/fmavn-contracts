"""Check the Markdown files: decision records, index, links and JSON examples.

Usage: python3 -I scripts/check_docs.py

Exits 1 and lists every problem with its file and line.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
RECORD_FOLDER = REPOSITORY_ROOT / 'docs' / 'adr'
SKIPPED_FOLDERS = {'node_modules', '.git', '.claude', '.agents'}

RECORD_NAME_PATTERN = re.compile(r'^(\d{4})-[a-z0-9]+(-[a-z0-9]+)*\.md$')
RECORD_STATUS_PATTERN = re.compile(r'^- \*\*Status\*\*: (Proposed|Accepted|Superseded by \[?\d{4}.*)$', re.MULTILINE)
RECORD_DATE_PATTERN = re.compile(r'^- \*\*Date\*\*: \d{4}-\d{2}-\d{2}\b', re.MULTILINE)
RECORD_TICKET_PATTERN = re.compile(r'^- \*\*Tickets\*\*: \S', re.MULTILINE)
REQUIRED_SECTIONS = ('Context', 'Decision', 'Consequences')
INDEX_ROW_PATTERN = re.compile(r'^\| \[(\d{4})\]\(([^)]+)\) \| (.+?) \| (.+?) \|$', re.MULTILINE)

LINK_PATTERN = re.compile(r'\[[^\]]*\]\(<?([^)\s>]+)>?(?: "[^"]*")?\)')
CODE_FENCE_PATTERN = re.compile(r'^\s*(```+|~~~+)\s*(\w*)')
INLINE_CODE_PATTERN = re.compile(r'`[^`]*`')
EXTERNAL_LINK_PATTERN = re.compile(r'^[a-z][a-z0-9+.-]*:', re.IGNORECASE)


def show_path(file_path):
    return file_path.relative_to(REPOSITORY_ROOT).as_posix()


def find_markdown_files():
    return sorted(
        file_path for file_path in REPOSITORY_ROOT.rglob('*.md')
        if not SKIPPED_FOLDERS & set(file_path.relative_to(REPOSITORY_ROOT).parts)
    )


def read_section_text(record_text, section_name):
    section_match = re.search(rf'^## {section_name}\n(.*?)(?=^## |\Z)', record_text, re.MULTILINE | re.DOTALL)
    return section_match.group(1).strip() if section_match else None


def check_record_file(record_path, record_number, problem_items):
    record_text = record_path.read_text(encoding='utf-8')
    record_name = show_path(record_path)

    if not record_text.startswith(f'# {record_number}. '):
        problem_items.append(f'{record_name}:1 the title must start with "# {record_number}. "')
    for field_name, field_pattern in (
        ('Status', RECORD_STATUS_PATTERN), ('Date', RECORD_DATE_PATTERN), ('Tickets', RECORD_TICKET_PATTERN),
    ):
        if not field_pattern.search(record_text):
            problem_items.append(f'{record_name} has no valid "- **{field_name}**:" line (see 0000-template.md)')
    for section_name in REQUIRED_SECTIONS:
        if not read_section_text(record_text, section_name):
            problem_items.append(f'{record_name} has no "## {section_name}" section, or it is empty')
    status_match = RECORD_STATUS_PATTERN.search(record_text)
    if status_match and status_match.group(1) == 'Proposed' and not read_section_text(record_text, 'Options'):
        problem_items.append(f'{record_name} is Proposed, so it needs an "## Options" section')


def check_records(problem_items):
    record_map = {}
    for record_path in sorted(RECORD_FOLDER.glob('*.md')):
        if record_path.name in ('README.md', '0000-template.md'):
            continue
        name_match = RECORD_NAME_PATTERN.match(record_path.name)
        if not name_match:
            problem_items.append(f'{show_path(record_path)} must be named NNNN-short-title.md')
            continue
        record_number = name_match.group(1)
        if record_number in record_map:
            problem_items.append(f'{show_path(record_path)} uses number {record_number} again')
        record_map[record_number] = record_path
        check_record_file(record_path, record_number, problem_items)

    expected_numbers = [f'{number:04d}' for number in range(1, len(record_map) + 1)]
    if sorted(record_map) != expected_numbers:
        problem_items.append(f'docs/adr numbers must run from 0001 without gaps, found {", ".join(sorted(record_map))}')
    check_record_index(record_map, problem_items)


def check_record_index(record_map, problem_items):
    index_path = RECORD_FOLDER / 'README.md'
    index_text = index_path.read_text(encoding='utf-8')
    listed_numbers = []
    for row_match in INDEX_ROW_PATTERN.finditer(index_text):
        record_number, linked_file, listed_title, listed_status = row_match.groups()
        row_name = f'{show_path(index_path)}:{index_text.count(chr(10), 0, row_match.start()) + 1}'
        listed_numbers.append(record_number)
        record_path = record_map.get(record_number)
        if record_path is None or record_path.name != linked_file:
            problem_items.append(f'{row_name} links {record_number} to {linked_file}, which is not that record')
            continue
        record_text = record_path.read_text(encoding='utf-8')
        record_title = record_text.split('\n', 1)[0].removeprefix(f'# {record_number}. ')
        if listed_title != record_title:
            problem_items.append(f'{row_name} says "{listed_title}", the record says "{record_title}"')
        status_match = RECORD_STATUS_PATTERN.search(record_text)
        if status_match and listed_status.split()[0] != status_match.group(1).split()[0]:
            problem_items.append(f'{row_name} says "{listed_status}", the record says "{status_match.group(1)}"')
    if listed_numbers != sorted(record_map):
        problem_items.append(f'{show_path(index_path)} must list every record once, in order')


def make_heading_anchor(heading_text):
    plain_text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', heading_text).replace('`', '')
    return re.sub(r'[^\w\- ]', '', plain_text.strip().lower()).replace(' ', '-')


def split_code_blocks(markdown_text):
    """Return (prose lines, code blocks); prose keeps its line numbers, code lines become empty."""
    prose_lines = []
    code_blocks = []
    open_fence = None
    for line_number, line_text in enumerate(markdown_text.split('\n'), start=1):
        fence_match = CODE_FENCE_PATTERN.match(line_text)
        if open_fence is None and fence_match:
            open_fence = fence_match.group(1)
            code_blocks.append((line_number, fence_match.group(2).lower(), []))
            prose_lines.append('')
        elif open_fence is not None:
            if line_text.strip().startswith(open_fence):
                open_fence = None
            else:
                code_blocks[-1][2].append(line_text)
            prose_lines.append('')
        else:
            prose_lines.append(line_text)
    return prose_lines, code_blocks


def find_heading_anchors(markdown_path):
    prose_lines, _ = split_code_blocks(markdown_path.read_text(encoding='utf-8'))
    return {
        make_heading_anchor(line_text.lstrip('#'))
        for line_text in prose_lines if re.match(r'^#{1,6} ', line_text)
    }


def check_links(markdown_path, prose_lines, problem_items):
    for line_number, line_text in enumerate(prose_lines, start=1):
        for link_target in LINK_PATTERN.findall(INLINE_CODE_PATTERN.sub('code', line_text)):
            if EXTERNAL_LINK_PATTERN.match(link_target):
                continue
            file_part, _, anchor_part = unquote(link_target).partition('#')
            target_path = (markdown_path.parent / file_part).resolve() if file_part else markdown_path
            if not target_path.exists():
                problem_items.append(f'{show_path(markdown_path)}:{line_number} links to missing file {file_part}')
            elif anchor_part and target_path.suffix == '.md' and anchor_part not in find_heading_anchors(target_path):
                problem_items.append(f'{show_path(markdown_path)}:{line_number} links to missing heading #{anchor_part}')


def check_json_examples(markdown_path, code_blocks, problem_items):
    for line_number, language_name, code_lines in code_blocks:
        if language_name != 'json':
            continue
        try:
            json.loads('\n'.join(code_lines))
        except json.JSONDecodeError as json_error:
            problem_items.append(f'{show_path(markdown_path)}:{line_number + json_error.lineno} invalid JSON: {json_error.msg}')


def run_all_checks():
    problem_items = []
    check_records(problem_items)
    for markdown_path in find_markdown_files():
        prose_lines, code_blocks = split_code_blocks(markdown_path.read_text(encoding='utf-8'))
        check_links(markdown_path, prose_lines, problem_items)
        check_json_examples(markdown_path, code_blocks, problem_items)
    return problem_items


if __name__ == '__main__':
    found_problems = run_all_checks()
    for problem_text in found_problems:
        print(problem_text)
    print(f'{len(found_problems)} problem(s) in the docs')
    sys.exit(1 if found_problems else 0)
