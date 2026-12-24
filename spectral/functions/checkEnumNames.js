const SNAKE_CASE_PATTERN = /^[a-z][a-z0-9]*(_[a-z0-9]+)*$/;

// ISO 4217 codes are uppercase (section 5).
const EXEMPT_SCHEMA_TITLE = 'CurrencyCode';

export default function checkEnumNames(enumSchema, _options, ruleContext) {
  if (!Array.isArray(enumSchema.enum) || enumSchema.title === EXEMPT_SCHEMA_TITLE) {
    return [];
  }

  return enumSchema.enum
    .map((enumValue, valueIndex) => ({ enumValue, valueIndex }))
    .filter(({ enumValue }) => enumValue !== null && !(typeof enumValue === 'string' && SNAKE_CASE_PATTERN.test(enumValue)))
    .map(({ enumValue, valueIndex }) => ({
      message: `Enum value ${JSON.stringify(enumValue)} must be a lowercase snake_case string (section 7).`,
      path: [...ruleContext.path, 'enum', valueIndex],
    }));
}
