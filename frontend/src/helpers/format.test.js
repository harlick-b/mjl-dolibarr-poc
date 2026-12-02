import { expect, test } from 'vitest'
import {
  formatDate,
  formatDateTime,
  formatExactNumber,
  formatExactPercentage,
  formatPhysicalProgress,
  formatXof,
} from './format'

test('exact decimal formatting can be reused with or without a percent suffix', () => {
  expect(formatExactNumber('0.00')).toBe('0')
  expect(formatExactNumber('99.50')).toBe('99,5')
  expect(formatExactPercentage('99.50')).toBe('99,5 %')
})

test('physical progress rounds to a whole percent without completing early', () => {
  expect(formatPhysicalProgress('37.50')).toBe('38 %')
  expect(formatPhysicalProgress('99.99')).toBe('99 %')
  expect(formatPhysicalProgress('100.00')).toBe('100 %')
})

test('date-only values keep their calendar day and invalid dates stay unknown', () => {
  expect(formatDate('2026-11-12')).toBe('12 novembre 2026')
  expect(formatDate('2026-11-12T23:30:00Z')).toBe('12 novembre 2026')
  expect(formatDate('2026-02-30')).toBe('—')
  expect(formatDate('12/11/2026')).toBe('—')
  expect(formatDate('2026-11-12Tinvalid')).toBe('—')
  expect(formatDate(null)).toBe('—')
})

test('timestamps use Benin time even when UTC falls on the previous day', () => {
  expect(formatDateTime('2026-09-28T23:30:00Z')).toBe(
    '29 septembre 2026 à 00:30',
  )
  expect(formatDateTime('invalid')).toBe('—')
  expect(formatDateTime(null)).toBe('—')
})

test('XOF formatting preserves exact amounts and distinguishes unknown from zero', () => {
  for (const missing of [null, undefined, ''])
    expect(formatXof(missing)).toBe('—')
  expect(formatXof('0')).toBe('0 F CFA')
  expect(formatXof('1250000').replaceAll('\u202f', ' ')).toBe('1 250 000 F CFA')
  expect(formatXof('9007199254740993').replaceAll('\u202f', ' ')).toBe(
    '9 007 199 254 740 993 F CFA',
  )
  expect(formatXof('12.5')).toBe('—')
  expect(formatXof('inconnu')).toBe('—')
  expect(formatXof(Number.MAX_SAFE_INTEGER + 1)).toBe('—')
  expect(formatXof(-1)).toBe('-1 F CFA')
})
