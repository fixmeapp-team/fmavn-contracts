import readSchemaShape from './readSchemaShape.js';

const LIST_FIELDS = ['items', 'next_cursor', 'has_more'];

export default function checkListShape(responseSchema) {
  if ([responseSchema?.type].flat().includes('array')) {
    return [{ message: 'A list must be an object with items, next_cursor and has_more, not a bare array (section 8).' }];
  }

  const { fieldMap, requiredFields } = readSchemaShape(responseSchema);
  if (!fieldMap.items) {
    return [];
  }

  const missingFields = LIST_FIELDS.filter((fieldName) => !fieldMap[fieldName] || !requiredFields.has(fieldName));

  return missingFields.length === 0
    ? []
    : [{ message: `A list must have and require ${missingFields.join(', ')}; build it with allOf and ListPage (section 8).` }];
}
