import { expect, test } from 'vitest';
import { title } from './title.js';

test('the test setup works', () => {
  expect(title).toBe('Seen Twice');
});
