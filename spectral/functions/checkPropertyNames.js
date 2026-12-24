const SNAKE_CASE_PATTERN = /^[a-z][a-z0-9]*(_[a-z0-9]+)*$/;
const BOOLEAN_PREFIX_PATTERN = /^(is|has|can)_/;

const hasSchemaType = (fieldSchema, typeName) => [fieldSchema.type].flat().includes(typeName);

function findNameProblem(fieldName, fieldSchema) {
  if (!SNAKE_CASE_PATTERN.test(fieldName)) {
    return 'must be snake_case';
  }
  if (fieldSchema.format === 'date-time' && !fieldName.endsWith('_at')) {
    return 'is a timestamp, so it must end in _at';
  }
  if (fieldName.endsWith('_at') && fieldSchema.format !== 'date-time') {
    return 'ends in _at, so it must be a timestamp (format: date-time)';
  }
  if (fieldSchema.format === 'date' && !fieldName.endsWith('_on')) {
    return 'is a date, so it must end in _on';
  }
  if (fieldSchema.format === 'uuid' && fieldName !== 'id' && !fieldName.endsWith('_id')) {
    return 'refers to a resource, so it must end in _id';
  }
  if (hasSchemaType(fieldSchema, 'boolean') && !BOOLEAN_PREFIX_PATTERN.test(fieldName)) {
    return 'is a boolean, so it must start with is_, has_ or can_';
  }

  return null;
}

export default function checkPropertyNames(propertyMap, _options, ruleContext) {
  // An example or default may hold a "properties" key of its own.
  if (!propertyMap || typeof propertyMap !== 'object' || Array.isArray(propertyMap)) {
    return [];
  }

  return Object.entries(propertyMap)
    .map(([fieldName, fieldSchema]) => ({ fieldName, nameProblem: findNameProblem(fieldName, fieldSchema ?? {}) }))
    .filter(({ nameProblem }) => nameProblem)
    .map(({ fieldName, nameProblem }) => ({
      message: `Field "${fieldName}" ${nameProblem} (section 1).`,
      path: [...ruleContext.path, fieldName],
    }));
}
