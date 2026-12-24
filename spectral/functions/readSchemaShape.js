// Collects the fields and the required names of a schema and everything it
// joins with allOf.
export default function readSchemaShape(schemaNode) {
  const fieldMap = { ...(schemaNode?.properties ?? {}) };
  const requiredFields = new Set(schemaNode?.required ?? []);

  for (const joinedSchema of schemaNode?.allOf ?? []) {
    const joinedShape = readSchemaShape(joinedSchema);
    Object.assign(fieldMap, joinedShape.fieldMap);
    joinedShape.requiredFields.forEach((fieldName) => requiredFields.add(fieldName));
  }

  return { fieldMap, requiredFields };
}
