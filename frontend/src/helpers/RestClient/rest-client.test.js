import { beforeEach, expect, test, vi } from 'vitest'
import axios from 'axios'
import { RestClient } from './index'
import { QueryClient } from '@tanstack/react-query'
import { createAccessCoordinator } from '@/context/AccessProvider'

vi.mock('axios', () => ({
  default: {
    isCancel: (error) => error?.code === 'ERR_CANCELED',
    request: vi.fn(),
  },
}))

beforeEach(() => {
  axios.request.mockReset()
})

function verifiedSession() {
  return {
    state: 'verified',
    csrf: 'csrf-current',
    user: {
      id: 'agent-1',
      email: 'agent@example.test',
      role: 'AGENT_SAISIE',
    },
    expires_at: new Date(Date.now() + 60_000).toISOString(),
  }
}

test('sends JSON writes through Axios with same-origin credentials and CSRF', async () => {
  axios.request.mockResolvedValueOnce({
    status: 200,
    data: JSON.stringify({ id: 'project-1', amount: '9007199254740993' }),
    headers: {},
  })

  const result = await new RestClient().request('/api/v1/projects', {
    method: 'POST',
    csrf: 'csrf-current',
    body: { name: 'Projet' },
  })

  expect(result).toEqual({
    id: 'project-1',
    amount: '9007199254740993',
  })
  expect(axios.request).toHaveBeenCalledWith(
    expect.objectContaining({
      url: '/api/v1/projects',
      method: 'POST',
      withCredentials: true,
      data: { name: 'Projet' },
      headers: expect.objectContaining({
        'Content-Type': 'application/json',
        'X-CSRF-Token': 'csrf-current',
      }),
    }),
  )
})

test('Partner resource methods use slash routes and preserve list metadata', async () => {
  axios.request
    .mockResolvedValueOnce({
      status: 200,
      data: JSON.stringify({
        object: 'list',
        count: 1,
        data: [{ id: 'partner-1', name: 'Partenaire' }],
        next: '/api/v1/partners/?limit=60&cursor=next',
        previous: null,
      }),
      headers: {},
    })
    .mockResolvedValueOnce({
      status: 201,
      data: JSON.stringify({ id: 'partner-2', name: 'Nouveau' }),
      headers: { location: '/api/v1/partners/partner-2/' },
    })
    .mockResolvedValueOnce({
      status: 200,
      data: JSON.stringify({ id: 'partner-1', name: 'Corrigé' }),
      headers: {},
    })
  const client = new RestClient()

  const page = await client.list('/api/v1/partners', { limit: 60 })({})
  expect(page).toEqual(
    Object.assign([{ id: 'partner-1', name: 'Partenaire' }], {
      object: 'list',
      count: 1,
      next: '/api/v1/partners/?limit=60&cursor=next',
      previous: null,
    }),
  )
  const created = await client.create(
    '/api/v1/partners',
    { name: 'Nouveau' },
    { csrf: 'csrf-current' },
  )
  const updated = await client.update(
    '/api/v1/partners',
    { name: 'Corrigé' },
    'partner-1',
    { csrf: 'csrf-current' },
  )

  expect(created.data).toEqual({ id: 'partner-2', name: 'Nouveau' })
  expect(created.status).toBe(201)
  expect(updated.data).toEqual({ id: 'partner-1', name: 'Corrigé' })
  expect(
    axios.request.mock.calls.map(([config]) => [config.method, config.url]),
  ).toEqual([
    ['GET', '/api/v1/partners/?limit=60'],
    ['POST', '/api/v1/partners/'],
    ['PUT', '/api/v1/partners/partner-1/'],
  ])
})

test('retrieve builds an encoded canonical resource query and forwards cancellation', async () => {
  const client = new RestClient()
  const activity = { id: 'activity /1', name: 'Activité' }
  client.request = vi.fn(() => Promise.resolve(activity))
  const signal = new AbortController().signal

  const result = await client.retrieve(
    '/api/v1/partner-portal/activities',
    'activity /1',
    { view: 'public' },
  )({ signal })

  expect(result).toEqual(activity)
  expect(client.request).toHaveBeenCalledWith(
    '/api/v1/partner-portal/activities/activity%20%2F1/?view=public',
    { signal },
  )
})

test('patch sends an encoded canonical resource mutation and returns its response', async () => {
  const client = new RestClient()
  client.request = vi.fn(() =>
    Promise.resolve({ data: { id: 'activity /1', version: 2 }, status: 200 }),
  )
  const signal = new AbortController().signal

  const response = await client.patch(
    '/api/v1/activities',
    { expected_version: 1, name: 'Draft corrected' },
    'activity /1',
    { csrf: 'csrf-current', signal },
  )

  expect(response).toEqual({
    data: { id: 'activity /1', version: 2 },
    status: 200,
  })
  expect(client.request).toHaveBeenCalledWith(
    '/api/v1/activities/activity%20%2F1/',
    {
      csrf: 'csrf-current',
      signal,
      method: 'PATCH',
      body: { expected_version: 1, name: 'Draft corrected' },
      returnResponse: true,
    },
  )
})

test('replace sends a canonical collection PUT and returns its response', async () => {
  const client = new RestClient()
  client.request = vi.fn(() =>
    Promise.resolve({ data: { id: 'activity-1', version: 3 }, status: 200 }),
  )
  const body = { expected_version: 2, agent_ids: ['agent-1'] }

  const response = await client.replace(
    '/api/v1/activities/activity-1/assignments',
    body,
    { csrf: 'csrf-current' },
  )

  expect(response.data).toEqual({ id: 'activity-1', version: 3 })
  expect(client.request).toHaveBeenCalledWith(
    '/api/v1/activities/activity-1/assignments/',
    {
      csrf: 'csrf-current',
      method: 'PUT',
      body,
      returnResponse: true,
    },
  )
})

test('sends protected file bodies without forcing a JSON content type', async () => {
  const file = new File(['evidence'], 'evidence.pdf', {
    type: 'application/pdf',
  })
  axios.request.mockResolvedValueOnce({
    status: 201,
    data: JSON.stringify({ id: 'document-1' }),
    headers: {},
  })

  await new RestClient().request('/api/v1/activities/activity-1/documents/', {
    method: 'POST',
    csrf: 'csrf-current',
    rawBody: file,
  })

  const config = axios.request.mock.calls[0][0]
  expect(config.data).toBe(file)
  expect(config.headers['X-CSRF-Token']).toBe('csrf-current')
  expect(config.headers).not.toHaveProperty('Content-Type')
})

test('returns null for an empty success response', async () => {
  axios.request.mockResolvedValueOnce({ status: 204, data: '', headers: {} })

  await expect(
    new RestClient().request('/api/v1/notifications/item-1', {
      method: 'DELETE',
      csrf: 'csrf-current',
    }),
  ).resolves.toBeNull()
})

test('returns protected downloads with a safe response filename', async () => {
  const blob = new Blob(['report'], { type: 'text/csv' })
  axios.request.mockResolvedValueOnce({
    status: 200,
    data: blob,
    headers: {
      'content-disposition': 'attachment; filename="audit-2027.csv"',
    },
  })

  await expect(
    new RestClient().download('/api/v1/audit/export'),
  ).resolves.toEqual({ blob, filename: 'audit-2027.csv' })
  expect(axios.request).toHaveBeenCalledWith(
    expect.objectContaining({ responseType: 'blob', withCredentials: true }),
  )
})

test('rejects malformed success data without exposing the Axios response', async () => {
  axios.request.mockResolvedValueOnce({
    status: 200,
    data: '{invalid',
    headers: { authorization: 'synthetic-secret' },
  })

  await expect(
    new RestClient().request('/api/v1/projects'),
  ).rejects.toMatchObject({ name: 'ApiError', kind: 'malformed' })
})

test('preserves safe API messages and field issues for form owners', async () => {
  axios.request.mockResolvedValueOnce({
    status: 422,
    data: JSON.stringify({
      code: 'input_invalid',
      message: 'Vérifiez les informations saisies.',
      fields: [
        {
          path: ['name'],
          code: 'missing',
          message: 'Renseignez le nom du PTA.',
        },
      ],
    }),
    headers: {},
  })

  await expect(
    new RestClient().request('/api/v1/projects/project-1/ptas/', {
      method: 'POST',
      body: {},
    }),
  ).rejects.toMatchObject({
    message: 'Vérifiez les informations saisies.',
    code: 'input_invalid',
    fields: [
      { path: ['name'], code: 'missing', message: 'Renseignez le nom du PTA.' },
    ],
  })
})

test('normalizes Axios network failures to the safe client error', async () => {
  axios.request.mockRejectedValueOnce({
    message: 'socket failed',
    config: { headers: { authorization: 'synthetic-secret' } },
  })

  const request = new RestClient().request('/api/v1/projects')
  await expect(request).rejects.toMatchObject({
    name: 'ApiError',
    kind: 'network',
  })
  await expect(request).rejects.not.toHaveProperty('config')
})

test('rejects an untrusted API URL before credentials can be sent', async () => {
  await expect(
    new RestClient().request('https://attacker.example/api/v1/projects'),
  ).rejects.toMatchObject({ code: 'untrusted_api_url', kind: 'request' })
  expect(axios.request).not.toHaveBeenCalled()
})

test('access cleanup aborts an in-flight protected request', async () => {
  let cleanup
  const unregister = vi.fn()
  const client = new RestClient()
  client.configureAccess({
    getSnapshot: () => ({ generation: 1 }),
    registerCleanup: (callback) => {
      cleanup = callback
      return unregister
    },
  })
  axios.request.mockImplementation(
    ({ signal }) =>
      new Promise((_resolve, reject) => {
        signal.addEventListener(
          'abort',
          () => reject({ code: 'ERR_CANCELED' }),
          { once: true },
        )
      }),
  )

  const request = client.request('/api/v1/projects')
  cleanup()

  await expect(request).rejects.toMatchObject({ name: 'AbortError' })
  expect(unregister).toHaveBeenCalledOnce()
})

test('a protected 401 masks access without waiting for its response body', async () => {
  const requestFailed = vi.fn()
  const client = new RestClient()
  client.configureAccess({
    getSnapshot: () => ({ generation: 1 }),
    registerCleanup: () => vi.fn(),
    requestFailed,
  })
  const body = vi.fn()
  axios.request.mockResolvedValue({
    status: 401,
    headers: {},
    get data() {
      body()
      return JSON.stringify({ code: 'session_expired' })
    },
  })
  const request = client.request('/api/v1/projects')
  await expect(request).rejects.toMatchObject({ status: 401 })
  expect(requestFailed).toHaveBeenCalledOnce()
  expect(body).not.toHaveBeenCalled()
})

test('an obsolete protected response cannot trigger current-generation handling', async () => {
  let generation = 1
  let finish
  const requestFailed = vi.fn()
  const client = new RestClient()
  client.configureAccess({
    getSnapshot: () => ({ generation }),
    registerCleanup: () => vi.fn(),
    requestFailed,
  })
  axios.request.mockImplementation(
    () =>
      new Promise((resolve) => {
        finish = resolve
      }),
  )
  const request = client.request('/api/v1/projects')
  generation += 1
  finish({ status: 401, data: '', headers: {} })
  await expect(request).rejects.toMatchObject({ name: 'AbortError' })
  expect(requestFailed).not.toHaveBeenCalled()
})

test('Retry-After prevents resubmission until the server window ends', async () => {
  vi.useFakeTimers()
  try {
    vi.setSystemTime(new Date('2027-01-01T00:00:00Z'))
    axios.request.mockResolvedValue({
      status: 429,
      data: JSON.stringify({ code: 'limited' }),
      headers: { 'retry-after': '2' },
    })
    const client = new RestClient()

    await expect(client.request('/api/v1/projects')).rejects.toMatchObject({
      status: 429,
      retryAt: Date.parse('2027-01-01T00:00:02Z'),
    })
    await expect(client.request('/api/v1/projects')).rejects.toMatchObject({
      status: 429,
      kind: 'rate_limit',
    })
    expect(axios.request).toHaveBeenCalledOnce()

    await vi.advanceTimersByTimeAsync(2_000)
    await expect(client.request('/api/v1/projects')).rejects.toMatchObject({
      status: 429,
    })
    expect(axios.request).toHaveBeenCalledTimes(2)
  } finally {
    vi.useRealTimers()
  }
})

test('csrf_invalid revalidates once without replaying the rejected write', async () => {
  const client = new RestClient()
  const writes = vi.fn()
  axios.request.mockImplementation(async ({ url, data }) => {
    if (url.endsWith('/auth/session'))
      return {
        status: 200,
        data: JSON.stringify(verifiedSession()),
        headers: {},
      }
    writes(data)
    return {
      status: 403,
      data: JSON.stringify({ code: 'csrf_invalid' }),
      headers: {},
    }
  })
  const coordinator = createAccessCoordinator({
    queryClient: new QueryClient(),
    readSession: ({ signal }) => client.auth('session', { signal }),
  })
  client.configureAccess(coordinator)
  await coordinator.verify()

  await expect(
    client.request('/api/v1/projects', {
      method: 'POST',
      csrf: 'stale',
      body: { name: 'Projet' },
    }),
  ).rejects.toMatchObject({ status: 403, code: 'csrf_invalid' })
  await vi.waitFor(() =>
    expect(coordinator.getSnapshot().status).toBe('verified'),
  )

  expect(writes).toHaveBeenCalledOnce()
  expect(
    axios.request.mock.calls.filter(([config]) =>
      config.url.endsWith('/auth/session'),
    ),
  ).toHaveLength(2)
})

test('an ordinary protected 403 remains local and does not revalidate', async () => {
  const client = new RestClient()
  axios.request.mockImplementation(async ({ url }) =>
    url.endsWith('/auth/session')
      ? {
          status: 200,
          data: JSON.stringify(verifiedSession()),
          headers: {},
        }
      : {
          status: 403,
          data: JSON.stringify({ code: 'forbidden' }),
          headers: {},
        },
  )
  const coordinator = createAccessCoordinator({
    queryClient: new QueryClient(),
    readSession: ({ signal }) => client.auth('session', { signal }),
  })
  client.configureAccess(coordinator)
  await coordinator.verify()

  await expect(client.request('/api/v1/projects')).rejects.toMatchObject({
    status: 403,
    code: 'forbidden',
  })

  expect(coordinator.getSnapshot().status).toBe('verified')
  expect(
    axios.request.mock.calls.filter(([config]) =>
      config.url.endsWith('/auth/session'),
    ),
  ).toHaveLength(1)
})
