import readSchemaShape from './readSchemaShape.js';

const ID_SEGMENT_PATTERN = /^\{.*_id\}$/;

const isPluralWord = (pathSegment) => /[^s]s$/.test(pathSegment);

function returnsList(pathItem) {
  const listSchema = pathItem?.get?.responses?.['200']?.content?.['application/json']?.schema;

  return Boolean(readSchemaShape(listSchema).fieldMap.items);
}

export default function checkCollectionNames(pathMap, _options, ruleContext) {
  const nameProblems = [];

  for (const [pathName, pathItem] of Object.entries(pathMap ?? {})) {
    const pathSegments = pathName.split('/').filter(Boolean);

    pathSegments.forEach((pathSegment, segmentIndex) => {
      const isLastSegment = segmentIndex === pathSegments.length - 1;
      const isCollection = ID_SEGMENT_PATTERN.test(pathSegments[segmentIndex + 1] ?? '')
        || (isLastSegment && returnsList(pathItem));

      if (isCollection && !isPluralWord(pathSegment)) {
        nameProblems.push({
          message: `Collection "${pathSegment}" in ${pathName} must be a plural noun (section 2).`,
          path: [...ruleContext.path, pathName],
        });
      }
    });
  }

  return nameProblems;
}
