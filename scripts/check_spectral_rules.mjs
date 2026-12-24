// Checks that every Spectral rule still finds the mistake it is there for.
//
// Usage: node scripts/check_spectral_rules.mjs
//
// A rule whose path no longer matches anything passes silently, so the rules
// run on a file that breaks each of them.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const BROKEN_CONTRACT_PATH = 'spectral/tests/broken-openapi.yaml';
const RULESET_PATH = '.spectral.yaml';
const BREAKS_COMMENT_PATTERN = /# breaks: ([\w-]+)$/;

function readExpectedProblems() {
  return readFileSync(BROKEN_CONTRACT_PATH, 'utf8')
    .split('\n')
    .map((sourceLine, lineIndex) => ({ lineNumber: lineIndex + 1, ruleName: sourceLine.match(BREAKS_COMMENT_PATTERN)?.[1] }))
    .filter(({ ruleName }) => ruleName)
    .map(({ lineNumber, ruleName }) => `line ${lineNumber}: ${ruleName}`);
}

function readReportedProblems() {
  const spectralRun = spawnSync(
    'npx',
    ['spectral', 'lint', BROKEN_CONTRACT_PATH, '--ruleset', RULESET_PATH, '--format', 'json', '--quiet'],
    { encoding: 'utf8' },
  );
  if (!spectralRun.stdout.trim().startsWith('[')) {
    throw new Error(`Spectral did not run: ${spectralRun.stdout}${spectralRun.stderr}`);
  }

  return JSON.parse(spectralRun.stdout).map(({ code, range }) => `line ${range.start.line + 1}: ${code}`);
}

const expectedProblems = readExpectedProblems();
const reportedProblems = readReportedProblems();
const untestedRules = [...readFileSync(RULESET_PATH, 'utf8').matchAll(/^ {2}(fixme-[\w-]+):$/gm)]
  .map(([, ruleName]) => ruleName)
  .filter((ruleName) => !expectedProblems.some((expectedProblem) => expectedProblem.endsWith(`: ${ruleName}`)));

const foundFailures = [
  ...expectedProblems.filter((problemText) => !reportedProblems.includes(problemText)).map((problemText) => `not reported: ${problemText}`),
  ...reportedProblems.filter((problemText) => !expectedProblems.includes(problemText)).map((problemText) => `not expected: ${problemText}`),
  ...untestedRules.map((ruleName) => `no mistake in ${BROKEN_CONTRACT_PATH} for ${ruleName}`),
];

foundFailures.forEach((failureText) => console.error(failureText));
console.log(`${foundFailures.length} problem(s) in the Spectral rules, ${expectedProblems.length} mistakes checked`);
process.exit(foundFailures.length === 0 ? 0 : 1);
