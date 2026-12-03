import { expect, test } from 'vitest'
import {
  activityDetailPeriodSpansYears,
  activityPeriodSpansYears,
  periodSpansYears,
} from './periods'

test('derives a multi-year period from the dates already returned by the PTA list', () => {
  expect(periodSpansYears('2027-11-01', '2028-02-01')).toBe(true)
  expect(periodSpansYears('2027-01-01', '2027-12-31')).toBe(false)
  expect(periodSpansYears(null, '2028-02-01')).toBe(false)
  expect(periodSpansYears('2027-02-30', '2028-02-01')).toBe(false)
})

test('uses the approved date pair whenever an approved revision exists', () => {
  expect(
    activityPeriodSpansYears({
      approved_revision_id: 'revision-1',
      approved_planned_start: '2027-11-01',
      approved_planned_end: null,
      planned_start: '2027-11-01',
      planned_end: '2028-02-01',
    }),
  ).toBe(false)
})

test('uses approved detail dates when available', () => {
  expect(
    activityDetailPeriodSpansYears({
      planned_start: '2027-01-01',
      planned_end: '2027-12-31',
      approved: { planned_start: '2027-11-01', planned_end: '2028-02-01' },
    }),
  ).toBe(true)
})
