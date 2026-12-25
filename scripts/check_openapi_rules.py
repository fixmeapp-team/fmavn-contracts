"""Check the bundled OpenAPI contract against rules from docs/conventions/api-naming.md.

Usage: python3 -I scripts/check_openapi_rules.py dist/openapi.yaml

Exits 1 and lists every violation when a rule is broken. Redocly lint covers OpenAPI
validity and example-to-schema checks, and Spectral (.spectral.yaml) covers names and
shapes. This script covers the shared components, the list of public endpoints, the
sign-in rules, the price examples, the address fields and the booking rules.
"""
import re
import sys
from pathlib import Path

import yaml

PUBLIC_PATH_ITEMS = {
    '/v1/health',
    '/v1/languages',
    '/v1/auth/otp',
    '/v1/auth/otp/verify',
    '/v1/auth/token/refresh',
    '/v1/provinces',
    '/v1/provinces/{province_code}/wards',
    '/v1/services',
    '/v1/services/{service_id}',
    '/v1/services/{service_id}/price',
}
OTP_REQUEST_STATUS_ITEMS = {'202', '400', '429'}
IDENTITY_ERROR_ITEMS = {
    'invalid_otp', 'otp_expired', 'otp_attempts_exceeded', 'rate_limited', 'account_disabled', 'refresh_token_reused',
}
ADDRESS_ANSWER_ONLY_ITEMS = {'id', 'province_name', 'ward_name', 'created_at'}
# Amounts that a request may carry, because the API only compares them.
COMPARED_AMOUNT_ITEMS = {('post', '/v1/bookings'): {'expected_total', 'currency'}}
AMOUNT_NAME_PATTERN = re.compile(r'(^|_)(price|amount|total|subtotal|discount|fee|vat|currency)(_|$)')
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


def check_money_schemas(contract_map, problem_items):
    schema_map = contract_map['components']['schemas']
    money_schema = schema_map['MoneyAmount']
    if money_schema.get('type') != 'integer':
        problem_items.append('A7 MoneyAmount must be an integer (whole đồng)')
    if schema_map['CurrencyCode'].get('enum') != ['VND']:
        problem_items.append('A7 CurrencyCode must allow only VND in v1')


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


def check_text_pattern(schema_name, text_pattern, accepted_items, rejected_items, problem_items):
    for sample_text in accepted_items:
        if not re.search(text_pattern, sample_text):
            problem_items.append(f'identity: {schema_name} must accept {sample_text}')
    for sample_text in rejected_items:
        if re.search(text_pattern, sample_text):
            problem_items.append(f'identity: {schema_name} must reject {sample_text}')


def collect_error_codes(contract_map, path_prefixes):
    error_codes = set()
    for path_name, path_value in contract_map['paths'].items():
        if not path_name.startswith(path_prefixes):
            continue
        for method_name, operation_value in path_value.items():
            if method_name not in HTTP_METHOD_ITEMS:
                continue
            for response_value in operation_value['responses'].values():
                content_map = resolve_local_ref(contract_map, response_value).get('content', {})
                problem_content = content_map.get(PROBLEM_MEDIA_TYPE, {})
                example_items = [problem_content.get('example', {})]
                example_items += [example_item['value'] for example_item in problem_content.get('examples', {}).values()]
                error_codes.update(example_item.get('code') for example_item in example_items)
    return error_codes


def check_identity_rules(contract_map, problem_items):
    schema_map = contract_map['components']['schemas']
    check_text_pattern(
        'PhoneNumber', schema_map['PhoneNumber']['pattern'],
        ['+84901234567', '+84351234567'], ['0901234567', '84901234567', '+8490123456', '+849012345678', '+14155550123'],
        problem_items,
    )
    check_text_pattern(
        'OtpVerification.code', schema_map['OtpVerification']['properties']['code']['pattern'],
        ['048213'], ['12345', '1234567', '12a456'],
        problem_items,
    )
    # Any other status could tell whether a phone number has an account.
    otp_statuses = set(contract_map['paths']['/v1/auth/otp']['post']['responses'])
    if otp_statuses != OTP_REQUEST_STATUS_ITEMS:
        problem_items.append(f'identity: POST /v1/auth/otp must answer only {sorted(OTP_REQUEST_STATUS_ITEMS)}')
    missing_codes = IDENTITY_ERROR_ITEMS - collect_error_codes(contract_map, ('/v1/auth', '/v1/me'))
    if missing_codes:
        problem_items.append(f'identity: no response example for {sorted(missing_codes)}')


def contains_money(contract_map, node_value):
    if isinstance(node_value, dict):
        ref_name = node_value.get('$ref', '')
        if ref_name.endswith(('/MoneyAmount', '/CurrencyCode')):
            return True
        if ref_name:
            return contains_money(contract_map, resolve_local_ref(contract_map, node_value))
        return any(contains_money(contract_map, child_value) for child_value in node_value.values())
    if isinstance(node_value, list):
        return any(contains_money(contract_map, child_value) for child_value in node_value)
    return False


def check_catalog_prices(contract_map, problem_items):
    """Only the API calculates prices, and every example adds up."""
    price_operation = contract_map['paths']['/v1/services/{service_id}/price']['post']
    request_content = price_operation['requestBody']['content']['application/json']
    if contains_money(contract_map, request_content['schema']):
        problem_items.append('catalog: the price request must not carry amounts')
    answer_content = price_operation['responses']['200']['content']['application/json']
    for example_name, example_item in answer_content['examples'].items():
        price_value = example_item['value']
        for price_line in price_value['lines']:
            if price_line['amount'] != price_line['quantity'] * price_line['unit_price']:
                problem_items.append(f'catalog: a line of price example {example_name} is not quantity x unit_price')
        if price_value['total'] != sum(price_line['amount'] for price_line in price_value['lines']):
            problem_items.append(f'catalog: the total of price example {example_name} is not the sum of its lines')


def list_property_names(contract_map, node_value):
    """The names of all fields of a schema, at every depth."""
    node_value = resolve_local_ref(contract_map, node_value)
    if isinstance(node_value, list):
        return {field_name for child_value in node_value for field_name in list_property_names(contract_map, child_value)}
    if not isinstance(node_value, dict):
        return set()
    property_map = node_value.get('properties', {})
    child_items = [*property_map.values(), node_value.get('items')]
    child_items += [node_value.get(keyword_name) for keyword_name in ('allOf', 'anyOf', 'oneOf')]
    return set(property_map) | list_property_names(contract_map, child_items)


def check_request_amounts(contract_map, problem_items):
    """No request sets an amount: apps never decide what something costs."""
    for path_name, path_value in contract_map['paths'].items():
        for method_name, operation_value in path_value.items():
            if method_name not in HTTP_METHOD_ITEMS or 'requestBody' not in operation_value:
                continue
            for content_value in operation_value['requestBody']['content'].values():
                field_names = list_property_names(contract_map, content_value['schema'])
                allowed_names = COMPARED_AMOUNT_ITEMS.get((method_name, path_name), set())
                for field_name in sorted(field_names - allowed_names):
                    if AMOUNT_NAME_PATTERN.search(field_name):
                        problem_items.append(f'money: {method_name.upper()} {path_name} must not take {field_name}')


def check_booking_rules(contract_map, problem_items):
    """Booking twice by accident is impossible, and every booking example adds up."""
    create_operation = contract_map['paths']['/v1/bookings']['post']
    key_items = [
        parameter_item for parameter_item in create_operation['parameters']
        if parameter_item.get('name') == 'Idempotency-Key'
    ]
    if not key_items or not key_items[0].get('required'):
        problem_items.append('booking: POST /v1/bookings must require an Idempotency-Key')
    for example_place, booking_value in find_booking_examples(contract_map):
        if booking_value['total'] != sum(price_line['amount'] for price_line in booking_value['lines']):
            problem_items.append(f'booking: the total of an example of {example_place} is not the sum of its lines')


def find_booking_examples(contract_map):
    for path_name, path_value in contract_map['paths'].items():
        if not path_name.startswith('/v1/bookings'):
            continue
        for method_name, operation_value in path_value.items():
            if method_name not in HTTP_METHOD_ITEMS:
                continue
            for response_value in operation_value['responses'].values():
                for content_value in resolve_local_ref(contract_map, response_value).get('content', {}).values():
                    example_items = [content_value.get('example', {})]
                    example_items += [example_item['value'] for example_item in content_value.get('examples', {}).values()]
                    for example_value in example_items:
                        for booking_value in example_value.get('items', [example_value.get('price', example_value)]):
                            if 'lines' in booking_value:
                                yield f'{method_name.upper()} {path_name}', booking_value


def check_address_rules(contract_map, problem_items):
    """Names come from the API, and every field of an address has a request to set it."""
    schema_map = contract_map['components']['schemas']
    answer_fields = set(schema_map['Address']['properties'])
    if set(schema_map['Address']['required']) != answer_fields:
        problem_items.append('customer: Address must require all of its fields')
    for schema_name in ('AddressCreate', 'AddressUpdate'):
        if set(schema_map[schema_name]['properties']) != answer_fields - ADDRESS_ANSWER_ONLY_ITEMS:
            problem_items.append(f'customer: {schema_name} must have every field of Address except {sorted(ADDRESS_ANSWER_ONLY_ITEMS)}')


def run_all_checks(contract_path):
    contract_map = load_contract(contract_path)
    problem_items = []
    for check_function in (
        check_problem_responses,
        check_money_schemas,
        check_localized_text,
        check_list_shape,
        check_security_rules,
        check_identity_rules,
        check_catalog_prices,
        check_address_rules,
        check_request_amounts,
        check_booking_rules,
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
