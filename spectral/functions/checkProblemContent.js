const PROBLEM_MEDIA_TYPE = 'application/problem+json';

export default function checkProblemContent(errorResponse) {
  const mediaTypes = Object.keys(errorResponse?.content ?? {});

  return mediaTypes.length === 1 && mediaTypes[0] === PROBLEM_MEDIA_TYPE
    ? []
    : [{ message: `An error response must be ${PROBLEM_MEDIA_TYPE} only, found: ${mediaTypes.join(', ') || 'no content'} (section 9).` }];
}
