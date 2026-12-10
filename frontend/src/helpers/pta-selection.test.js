import { afterEach, describe, expect, test } from 'vitest'
import { readPTASelection, writePTASelection } from './pta-selection'

afterEach(() => localStorage.clear())

describe('PTA selection preference', () => {
  test('is scoped to the account and section', () => {
    const user = { id: 'agent-1', role: 'AGENT_SAISIE' }
    writePTASelection(user, 'planning', { project: 'p1', pta: 'pta-2026' })

    expect(readPTASelection(user, 'planning')).toEqual({
      project: 'p1',
      pta: 'pta-2026',
    })
    expect(readPTASelection(user, 'execution')).toBeNull()
    expect(
      readPTASelection({ id: 'agent-2', role: 'AGENT_SAISIE' }, 'planning'),
    ).toBeNull()
  })

  test('ignores malformed or incomplete preferences', () => {
    localStorage.setItem('mjl.pta-selection:agent-1:planning', '{bad')
    expect(readPTASelection({ id: 'agent-1' }, 'planning')).toBeNull()
    localStorage.setItem(
      'mjl.pta-selection:agent-1:planning',
      JSON.stringify({ project: 'p1' }),
    )
    expect(readPTASelection({ id: 'agent-1' }, 'planning')).toBeNull()
  })
})
