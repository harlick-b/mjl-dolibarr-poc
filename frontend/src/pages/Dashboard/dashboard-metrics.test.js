import { expect, test } from 'vitest'
import { metricText } from './dashboard-metrics'

test('physical means round only after averaging and never imply premature completion', () => {
  const mean = (sum, count) =>
    metricText('mean_physical_progress', {
      availability: 'complete',
      sum_basis_points: sum,
      activity_count: count,
    })
  expect(mean('9899', 2)).toBe('49 %')
  expect(mean('19999', 2)).toBe('99 %')
  expect(mean('20000', 2)).toBe('100 %')
  expect(mean('10000', 4)).toBe('25 %')
})

test('large exact XOF, missing amounts and activity counts retain their meaning', () => {
  expect(
    metricText('approved_budget', {
      availability: 'complete',
      value: '9007199254740993',
    }),
  ).toBe('9 007 199 254 740 993 F CFA')
  expect(
    metricText('recorded_spending', { availability: 'complete', value: '0' }),
  ).toBe('0 F CFA')
  expect(
    metricText('recorded_spending', {
      availability: 'unavailable',
      value: null,
    }),
  ).toBe('Indisponible')
  expect(
    metricText('completed', { availability: 'complete', value: '1' }),
  ).toBe('1')
})
