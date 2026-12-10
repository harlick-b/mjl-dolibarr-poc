import { expect, test } from 'vitest'
import { choosePTAYear } from './pta-years'

test('project changes preserve existing selection, otherwise use calendar defaults', () => {
  expect(choosePTAYear([2029, 2026], 2030, 2026)).toBe(2026)
  expect(choosePTAYear([2029, 2026], 2029, 2026)).toBe(2029)
  expect(choosePTAYear([2029, 2023, 2024], null, 2026)).toBe(2024)
  expect(choosePTAYear([2029, 2028], null, 2026)).toBe(2028)
  expect(choosePTAYear([], null, 2026)).toBeNull()
})
