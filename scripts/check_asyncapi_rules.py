"""Check the bundled AsyncAPI contract against docs/conventions/api-naming.md, section 12.

Usage: python3 -I scripts/check_asyncapi_rules.py dist/asyncapi.yaml

Exits 1 and lists every violation. The AsyncAPI CLI covers validity and Spectral covers field
names; this script covers the envelope, the event names and the examples.
"""
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

EVENT_NAME_PATTERN = re.compile(r'^[a-z_]+\.[a-z_]+$')
ENVELOPE_FIELDS = ('event', 'id', 'occurred_at', 'data')
MESSAGE_REF_PREFIX = '#/components/messages/'


def load_contract(contract_path):
    """Load the YAML with timestamps as text, as they are in JSON."""
    loader_class = type('TextTimestampLoader', (yaml.SafeLoader,), {})
    loader_class.yaml_implicit_resolvers = {
        first_letter: [(tag_name, tag_pattern) for tag_name, tag_pattern in resolver_items if tag_name != 'tag:yaml.org,2002:timestamp']
        for first_letter, resolver_items in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
    return yaml.load(Path(contract_path).read_text(encoding='utf-8'), Loader=loader_class)


def resolve_local_ref(contract_map, node_value):
    while '$ref' in node_value:
        ref_parts = node_value['$ref'].removeprefix('#/').split('/')
        node_value = contract_map
        for ref_part in ref_parts:
            node_value = node_value[ref_part]
    return node_value


def read_schema_shape(contract_map, schema_value):
    """Merge the properties and required names of a schema and everything in its allOf."""
    schema_value = resolve_local_ref(contract_map, schema_value)
    field_map = {field_name: [field_schema] for field_name, field_schema in schema_value.get('properties', {}).items()}
    required_fields = set(schema_value.get('required', []))
    for joined_schema in schema_value.get('allOf', []):
        joined_fields, joined_required = read_schema_shape(contract_map, joined_schema)
        for field_name, field_schemas in joined_fields.items():
            field_map.setdefault(field_name, []).extend(field_schemas)
        required_fields |= joined_required
    return field_map, required_fields


def check_message(contract_map, message_key, message_value, problem_items):
    event_name = message_value.get('name', '')
    if not EVENT_NAME_PATTERN.match(event_name):
        problem_items.append(f'{message_key}: event name "{event_name}" must look like account.updated')

    field_map, required_fields = read_schema_shape(contract_map, message_value['payload'])
    for field_name in ENVELOPE_FIELDS:
        if field_name not in field_map or field_name not in required_fields:
            problem_items.append(f'{message_key}: payload must have and require "{field_name}"')
    if event_name not in [event_schema.get('const') for event_schema in field_map.get('event', [])]:
        problem_items.append(f'{message_key}: payload must fix "event" to "{event_name}"')

    check_examples(contract_map, message_key, message_value, problem_items)


def check_examples(contract_map, message_key, message_value, problem_items):
    # The payload keeps its local references, so the validator needs all components.
    payload_validator = Draft202012Validator(
        {'allOf': [message_value['payload']], 'components': contract_map['components']},
        format_checker=FormatChecker(),
    )
    example_items = message_value.get('examples', [])
    if not example_items:
        problem_items.append(f'{message_key}: needs an example')
    for example_item in example_items:
        for example_error in payload_validator.iter_errors(example_item['payload']):
            field_path = '.'.join(str(path_part) for path_part in example_error.absolute_path) or 'payload'
            problem_items.append(f'{message_key}: example "{example_item["name"]}", {field_path}: {example_error.message}')


def check_channel_messages(contract_map, problem_items):
    message_keys = set(contract_map['components']['messages'])
    channel_keys = {
        message_value['$ref'].removeprefix(MESSAGE_REF_PREFIX)
        for channel_value in contract_map['channels'].values()
        for message_value in channel_value['messages'].values()
    }
    operation_keys = {
        message_value['$ref'].rsplit('/', 1)[1]
        for operation_value in contract_map['operations'].values()
        for message_value in operation_value['messages']
    }
    for message_key in sorted(message_keys - (channel_keys & operation_keys)):
        problem_items.append(f'{message_key}: must be listed in the channel and in an operation')


def run_all_checks(contract_path):
    contract_map = load_contract(contract_path)
    problem_items = []
    for message_key, message_value in contract_map['components']['messages'].items():
        check_message(contract_map, message_key, message_value, problem_items)
    check_channel_messages(contract_map, problem_items)
    return problem_items


if __name__ == '__main__':
    contract_argument = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist/asyncapi.yaml')
    found_problems = run_all_checks(contract_argument)
    for problem_text in found_problems:
        print(problem_text)
    print(f'{len(found_problems)} problem(s) in {contract_argument}')
    sys.exit(1 if found_problems else 0)
