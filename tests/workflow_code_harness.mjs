import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const workflow = JSON.parse(
  fs.readFileSync(path.join(root, 'workflows', 'stackoverflow-topic-monitor.json'), 'utf8')
);
const node = workflow.nodes.find((item) => item.name === 'Keep new questions and build digest');
assert.ok(node, 'workflow must contain the Code node');
const code = node.parameters.jsCode;

const settings = {
  searchTerms: 'asyncio, pandas merge',
  site: 'stackoverflow',
  tagged: 'python',
  sort: 'relevance',
  maxPerTerm: 10,
  minScore: 0,
  onlyUnanswered: false,
  slackWebhookUrl: 'https://hooks.slack.com/services/REPLACE/WITH/YOUR/WEBHOOK',
};

function runCode(input, staticData, config = settings) {
  const $input = { all: () => input.map((json) => ({ json })) };
  const $getWorkflowStaticData = (scope) => {
    assert.equal(scope, 'global');
    return staticData;
  };
  const $ = (name) => {
    assert.equal(name, 'Set search settings');
    return { first: () => ({ json: config }) };
  };
  const fn = new Function('$input', '$getWorkflowStaticData', '$', code);
  return fn($input, $getWorkflowStaticData, $);
}

const baseQuestion = {
  question_id: 27435284,
  title: 'multiprocessing vs multithreading vs asyncio',
  link: 'https://stackoverflow.com/questions/27435284/multiprocessing-vs-multithreading-vs-asyncio',
  site: 'stackoverflow',
  tags: ['python', 'multithreading', 'python-3.x', 'multiprocessing', 'python-asyncio'],
  score: 400,
  view_count: 221682,
  answer_count: 13,
  is_answered: true,
  has_accepted_answer: true,
  created_date: '2014-12-12',
  last_activity_date: '2024-11-10',
  asker: 'user3654650',
  asker_reputation: 6433,
  query: 'asyncio',
};
const secondQuestion = {
  question_id: 49005651,
  title: 'How does asyncio actually work?',
  link: 'https://stackoverflow.com/questions/49005651/how-does-asyncio-actually-work',
  site: 'stackoverflow',
  tags: ['python', 'python-3.x', 'python-asyncio', 'python-internals'],
  score: 390,
  view_count: 119171,
  answer_count: 6,
  is_answered: true,
  has_accepted_answer: false,
  created_date: '2018-02-27',
  last_activity_date: '2026-02-02',
  asker: 'wvxvw',
  asker_reputation: 9760,
  query: 'asyncio',
};
const unansweredQuestion = {
  question_id: 99999999,
  title: 'Why does asyncio task cancellation hang?',
  link: 'https://stackoverflow.com/questions/99999999/why-does-asyncio-task-cancellation-hang',
  site: 'stackoverflow',
  tags: ['python', 'python-asyncio'],
  score: 5,
  view_count: 40,
  answer_count: 0,
  is_answered: false,
  has_accepted_answer: false,
  created_date: '2026-12-15',
  last_activity_date: '2026-12-15',
  asker: 'newdev',
  asker_reputation: 31,
  query: 'pandas merge',
};

// First run: all three are new, sorted by score then views, flat fields built for Sheets.
const state = {};
let out = runCode([secondQuestion, baseQuestion, unansweredQuestion], state);
assert.equal(out.length, 1);
assert.equal(out[0].json.count, 3);
assert.equal(out[0].json.subject, 'Stack Overflow monitor: 3 new questions');
assert.equal(out[0].json.site, 'stackoverflow');
assert.deepEqual(out[0].json.searchTerms, ['asyncio', 'pandas merge']);
assert.equal(out[0].json.slackWebhookUrl, settings.slackWebhookUrl);
assert.equal(out[0].json.questions[0].question_id, '27435284');
assert.equal(out[0].json.questions[0].title, 'multiprocessing vs multithreading vs asyncio');
assert.equal(out[0].json.questions[0].tags_text, 'python, multithreading, python-3.x, multiprocessing, python-asyncio');
assert.equal(out[0].json.questions[0].has_accepted_answer, true);
assert.equal(out[0].json.questions[0].unanswered, false);
assert.equal(out[0].json.questions[1].question_id, '49005651');
assert.equal(out[0].json.questions[1].has_accepted_answer, false);
assert.equal(out[0].json.questions[2].question_id, '99999999');
assert.equal(out[0].json.questions[2].unanswered, true);
assert.ok(out[0].json.digest.includes('Stack Overflow questions: 3 new questions (asyncio, pandas merge | tag python | stackoverflow)'));
assert.ok(out[0].json.digest.includes('\n\n1. multiprocessing vs multithreading vs asyncio\n'));
assert.ok(out[0].json.digest.includes('400 score | 221,682 views | 13 answers | accepted answer'));
assert.ok(out[0].json.digest.includes('stackoverflow | tags: python, multithreading, python-3.x, multiprocessing, python-asyncio | user3654650 (rep 6,433) | asked 2014-12-12'));
assert.ok(out[0].json.digest.includes('3. Why does asyncio task cancellation hang?\n5 score | 40 views | 0 answers | unanswered'));
assert.ok(out[0].json.digest.includes('https://stackoverflow.com/questions/27435284/multiprocessing-vs-multithreading-vs-asyncio'));
assert.ok(out[0].json.digest.includes('Powered by https://apify.com/benthepythondev/stackoverflow-scraper'));
assert.ok(state.stackoverflowSeen['27435284'] && state.stackoverflowSeen['49005651'] && state.stackoverflowSeen['99999999']);

// Second run with the same rows returns no items, so downstream nodes are skipped.
assert.deepEqual(runCode([baseQuestion, secondQuestion, unansweredQuestion], state), []);

// Only the unseen question is returned on a later run.
const laterQuestion = {
  ...baseQuestion,
  question_id: 88888888,
  title: 'pandas merge on large frames',
  score: 12,
  view_count: 100,
  answer_count: 1,
  has_accepted_answer: true,
  created_date: '2026-12-16',
};
out = runCode([baseQuestion, laterQuestion], state);
assert.equal(out.length, 1);
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.questions[0].question_id, '88888888');
assert.equal(out[0].json.subject, 'Stack Overflow monitor: 1 new question');
assert.ok(out[0].json.digest.includes('Stack Overflow questions: 1 new question'));
assert.ok(out[0].json.digest.includes('1 answer | accepted answer'));

// The Actor's empty-result marker and malformed rows are ignored.
assert.deepEqual(runCode([{ status: 'no_results' }], {}), []);
assert.deepEqual(runCode([], {}), []);
assert.deepEqual(runCode([{ status: 'no_results', question_id: 1 }], {}), []);

// A single JSON array item from the HTTP Request node is unwrapped.
out = runCode([[{ ...baseQuestion, question_id: 77777777 }]], {});
assert.equal(out[0].json.count, 1);

// Missing asker, title and site fall back to sensible defaults.
out = runCode([{ ...baseQuestion, question_id: 66666666, asker: '', title: '', site: '' }], {});
assert.equal(out[0].json.questions[0].asker, 'Unknown user');
assert.equal(out[0].json.questions[0].title, 'Untitled question');
assert.equal(out[0].json.questions[0].site, 'stackoverflow');

// minScore drops low-score questions and does not mark them as seen.
const scoreState = {};
out = runCode([baseQuestion, unansweredQuestion], scoreState, { ...settings, minScore: 100 });
assert.equal(out.length, 1);
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.questions[0].question_id, '27435284');
assert.ok(!scoreState.stackoverflowSeen['99999999']);

// onlyUnanswered keeps only zero-answer questions.
const answerState = {};
out = runCode([baseQuestion, unansweredQuestion], answerState, { ...settings, onlyUnanswered: true });
assert.equal(out[0].json.count, 1);
assert.equal(out[0].json.questions[0].question_id, '99999999');

// Seen IDs older than 30 days are pruned and may alert again.
const oldState = {
  stackoverflowSeen: {
    '27435284': Date.now() - 40 * 24 * 60 * 60 * 1000,
    stale: Date.now() - 40 * 24 * 60 * 60 * 1000,
  },
};
out = runCode([baseQuestion], oldState);
assert.equal(out[0].json.count, 1);
assert.ok(!('stale' in oldState.stackoverflowSeen));
assert.ok(oldState.stackoverflowSeen['27435284'] > Date.now() - 60 * 1000);

console.log('workflow code harness: all checks passed');
