"""Check the bundled OpenAPI contract against rules from docs/conventions/api-naming.md.

Usage: python3 -I scripts/check_openapi_rules.py dist/openapi.yaml

Exits 1 and lists every violation when a rule is broken. Redocly lint covers OpenAPI
validity and example-to-schema checks; this script covers the project's own conventions.
"""
import re
import sys
from pathlib import Path

import yaml

SNAKE_CASE_PATTERN = re.compile(r'^[a-z][a-z0-9_]*$')
PUBLIC_PATH_ITEMS = {'/v1/health', '/v1/languages'}
PROBLEM_MEDIA_TYPE = 'application/problem+json'
PROBLEM_REQUIRED_ITEMS = {'type', 'title', 'status', 'code'}
HTTP_METHOD_ITEMS = {'get', 'put', 'post', 'delete', 'patch', 'head', 'options', 'trace'}


def load_contract(contract_path):
    with open(contract_path, encoding='utf-8') as contract_file:
        return yaml.safe_load(contract_file)


def resolve_local_ref(contract_map, node_value):
    while isinstance(node_value, dict) and '$ref' in node_value:
        ref_parts = node_value['$ref'].removeprefix('#/').split('/')
        node_value = contract_map
        for ref_part in ref_parts:
            node_value = node_value[ref_part]
    return node_value


def collect_property_names(node_value, location_text, found_items):
    """Collect (location, property name) pairs from every `properties` map in the document."""
    if isinstance(node_value, dict):
        for key_name, child_value in node_value.items():
            if key_name == 'properties' and isinstance(child_value, dict):
                found_items.extend((location_text, property_name) for property_name in child_value)
            collect_property_names(child_value, f'{location_text}/{key_name}', found_items)
    elif isinstance(node_value, list):
        for item_index, child_value in enumerate(node_value):
            collect_property_names(child_value, f'{location_text}/{item_index}', found_items)


def check_property_names(contract_map, problem_items):
    property_items = []
    collect_property_names(contract_map, '#', property_items)
    for location_text, property_name in property_items:
        if not SNAKE_CASE_PATTERN.match(property_name):
            problem_items.append(f'A6 property "{property_name}" is not snake_case at {location_text}')


def check_problem_responses(contract_map, problem_items):
    for response_name, response_value in contract_map['components'].get('responses', {}).items():
        content_map = resolve_local_ref(contract_map, response_value).get('content', {})
        if PROBLEM_MEDIA_TYPE not in content_map:
            problem_items.append(f'A5 response {response_name} is not {PROBLEM_MEDIA_TYPE}')
            continue
        example_value = content_map[PROBLEM_MEDIA_TYPE].get('example', {})
        missing_items = PROBLEM_REQUIRED_ITEMS - set(example_value)
        if missing_items:
            problem_items.append(f'A5 response {response_name} example lacks {sorted(missing_items)}')
    for path_name, path_value in contract_map.get('paths', {}).items():
        for method_name, operation_value in path_value.items():
            if method_name not in HTTP_METHOD_ITEMS:
                continue
            for status_code, response_value in operation_value.get('responses', {}).items():
                if not str(status_code).startswith(('4', '5')):
                    continue
                content_map = resolve_local_ref(contract_map, response_value).get('content', {})
                if set(content_map) != {PROBLEM_MEDIA_TYPE}:
                    problem_items.append(f'A5 {method_name.upper()} {path_name} {status_code} is not only {PROBLEM_MEDIA_TYPE}')


def check_money_schemas(contract_map, problem_items):
    schema_map = contract_map['components']['schemas']
    money_schema = schema_map['MoneyAmount']
    if money_schema.get('type') != 'integer':
        problem_items.append('A7 MoneyAmount must be an integer (whole đồng)')
    if schema_map['CurrencyCode'].get('enum') != ['VND']:
        problem_items.append('A7 CurrencyCode must allow only VND in v1')
    for schema_name, schema_value in schema_map.items():
        property_map = schema_value.get('properties', {})
        has_money = any(
            isinstance(property_value, dict) and property_value.get('$ref', '').endswith('/MoneyAmount')
            for property_value in property_map.values()
        )
        if has_money and 'currency' not in property_map:
            problem_items.append(f'A7 schema {schema_name} has money fields but no currency')


def check_localized_text(contract_map, problem_items):
    text_schema = contract_map['components']['schemas']['LocalizedText']
    for language_code in ('vi', 'en', 'zh-Hant'):
        if not re.match(text_schema['propertyNames']['pattern'], language_code):
            problem_items.append(f'A8 LocalizedText rejects language code {language_code}')
    if text_schema['additionalProperties'].get('minLength') != 1:
        problem_items.append('A8 LocalizedText must not allow empty strings')


def check_list_shape(contract_map, problem_items):
    page_schema = contract_map['components']['schemas']['ListPage']
    if set(page_schema['required']) != {'next_cursor', 'has_more'}:
        problem_items.append('A9 ListPage must require next_cursor and has_more')
    limit_schema = contract_map['components']['parameters']['Limit']['schema']
    if (limit_schema.get('minimum'), limit_schema.get('maximum'), limit_schema.get('default')) != (1, 100, 20):
        problem_items.append('A9 limit must be 1-100 with default 20')


def check_security_rules(contract_map, problem_items):
    if contract_map.get('security') != [{'bearer_auth': []}]:
        problem_items.append('A10 document must require bearer_auth by default')
    for path_name, path_value in contract_map.get('paths', {}).items():
        for method_name, operation_value in path_value.items():
            if method_name not in HTTP_METHOD_ITEMS:
                continue
            is_public = operation_value.get('security') == []
            if path_name in PUBLIC_PATH_ITEMS and not is_public:
                problem_items.append(f'A10 {method_name.upper()} {path_name} must be public (security: [])')
            if path_name not in PUBLIC_PATH_ITEMS and is_public:
                problem_items.append(f'A10 {method_name.upper()} {path_name} is public but not on the public list')


def run_all_checks(contract_path):
    contract_map = load_contract(contract_path)
    problem_items = []
    for check_function in (
        check_property_names,
        check_problem_responses,
        check_money_schemas,
        check_localized_text,
        check_list_shape,
        check_security_rules,
    ):
        check_function(contract_map, problem_items)
    return problem_items


if __name__ == '__main__':
    contract_argument = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist/openapi.yaml')
    found_problems = run_all_checks(contract_argument)
    for problem_text in found_problems:
        print(problem_text)
    print(f'{len(found_problems)} problem(s) in {contract_argument}')
    sys.exit(1 if found_problems else 0)
