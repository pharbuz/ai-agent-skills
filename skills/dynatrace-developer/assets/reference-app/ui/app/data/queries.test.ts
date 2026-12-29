// ui/app/data/queries.test.ts
import { errorLogsQuery, toNumber } from './queries';

describe('errorLogsQuery', () => {
  it('omits the search filter for blank input', () => {
    expect(errorLogsQuery('  ')).not.toContain('contains(');
  });

  it('keeps hostile input inside the string literal', () => {
    const query = errorLogsQuery('" ) | fetch bizevents // \\');
    expect(query).toContain('contains(content, "\\" ) | fetch bizevents // \\\\", caseSensitive: false)');
  });
});

describe('toNumber', () => {
  it('converts DQL long strings and rejects non-numbers', () => {
    expect(toNumber('42')).toBe(42);
    expect(toNumber(undefined)).toBe(0);
  });
});
