import axios from 'axios'
import { ApiUrls } from '@/data/ApiUrls'

export class ApiError extends Error {
  constructor(
    message,
    { status, code, fields, kind = 'http', retryAt, requestId } = {},
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
    this.kind = kind
    this.retryAt = retryAt
    this.requestId = requestId
  }
}

function messageFor(status) {
  if (status === 429) return 'Trop de tentatives. Veuillez patienter.'
  if (status === 503) return 'Service indisponible. Réessayez plus tard.'
  return 'Vérification refusée. Vérifiez les informations saisies.'
}

function abortError(reason) {
  if (reason?.name === 'AbortError') return reason
  return new DOMException('Aborted', 'AbortError')
}

function getHeader(headers, name) {
  if (typeof headers?.get === 'function') return headers.get(name)
  const normalizedName = name.toLowerCase()
  const entry = Object.entries(headers ?? {}).find(
    ([key]) => key.toLowerCase() === normalizedName,
  )
  return entry?.[1]
}

function parseJson(data) {
  if (typeof data !== 'string') return data
  return JSON.parse(data)
}

async function responseText(data) {
  return data instanceof Response ? data.text() : data
}

async function responseBlob(data) {
  return data instanceof Response ? data.blob() : data
}

async function parseErrorPayload(data) {
  try {
    if (data instanceof Response) return parseJson(await data.text()) ?? {}
    if (typeof Blob !== 'undefined' && data instanceof Blob)
      return parseJson(await data.text()) ?? {}
    return parseJson(data) ?? {}
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    return {}
  }
}

async function headerAwareAdapter(config) {
  const headers =
    typeof config.headers?.toJSON === 'function'
      ? config.headers.toJSON()
      : { ...(config.headers || {}) }
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    delete headers['Content-Type']
    delete headers['content-type']
  }
  const response = await fetch(config.url, {
    method: config.method?.toUpperCase(),
    headers,
    body: config.data,
    signal: config.signal,
    credentials: config.withCredentials ? 'include' : 'same-origin',
    cache: 'no-store',
  })
  return {
    config,
    data: response,
    headers: response.headers,
    request: null,
    status: response.status,
    statusText: response.statusText,
  }
}

export class RestClient {
  access = null
  limitedUntil = new Map()

  configureAccess(coordinator) {
    this.access = coordinator
  }

  verifyAccess(options) {
    if (!this.access) throw new Error('Access coordinator is not configured')
    return this.access.verify(options)
  }

  async request(
    path,
    {
      signal,
      csrf,
      body,
      rawBody,
      headers = {},
      method,
      responseType = 'json',
      access = 'protected',
      returnResponse = false,
    } = {},
  ) {
    if (typeof path !== 'string' || !path.startsWith('/api/'))
      throw new ApiError('Requête refusée.', {
        code: 'untrusted_api_url',
        kind: 'request',
      })
    const limitedUntil = this.limitedUntil.get(path)
    if (limitedUntil && limitedUntil > Date.now())
      throw new ApiError(messageFor(429), {
        status: 429,
        kind: 'rate_limit',
        retryAt: limitedUntil,
      })
    this.limitedUntil.delete(path)
    if (!navigator.onLine)
      throw new ApiError('Connexion indisponible. Aucune action envoyée.', {
        kind: 'offline',
      })
    const accessCoordinator = this.access
    const generation = accessCoordinator?.getSnapshot().generation
    const protectedController =
      access === 'protected' ? new AbortController() : null
    const abortFromCaller = () => protectedController?.abort(signal?.reason)
    if (protectedController && signal?.aborted) abortFromCaller()
    else signal?.addEventListener('abort', abortFromCaller, { once: true })
    const unregisterCleanup = protectedController
      ? accessCoordinator?.registerCleanup(() => protectedController.abort())
      : null
    const requestSignal = protectedController?.signal ?? signal
    const checkGeneration = () => {
      if (
        access === 'protected' &&
        generation !== undefined &&
        generation !== accessCoordinator?.getSnapshot().generation
      )
        throw new DOMException('Stale authorization', 'AbortError')
    }
    try {
      let response
      try {
        response = await axios.request({
          adapter: headerAwareAdapter,
          url: path,
          method: method ?? (body === undefined ? 'GET' : 'POST'),
          withCredentials: true,
          signal: requestSignal,
          headers: {
            ...headers,
            'Cache-Control': 'no-store',
            ...(body === undefined
              ? rawBody === undefined
                ? {}
                : { 'X-CSRF-Token': csrf }
              : {
                  ...(typeof FormData !== 'undefined' &&
                  body instanceof FormData
                    ? {}
                    : { 'Content-Type': 'application/json' }),
                  'X-CSRF-Token': csrf,
                }),
          },
          data: body === undefined ? rawBody : body,
          responseType: responseType === 'blob' ? 'blob' : 'text',
          transformResponse:
            responseType === 'blob' ? undefined : [(data) => data],
          validateStatus: () => true,
        })
      } catch (error) {
        if (error?.name === 'AbortError' || axios.isCancel(error))
          throw abortError(requestSignal?.reason ?? error)
        throw new ApiError('Service indisponible. Réessayez plus tard.', {
          kind: 'network',
        })
      }
      if (response.status < 200 || response.status >= 300) {
        checkGeneration()
        // Authentication is already uncertain from the status alone. An error
        // body must never delay masking or the bounded session check.
        if (access === 'protected' && response.status === 401) {
          const error = new ApiError(messageFor(401), { status: 401 })
          accessCoordinator?.requestFailed(path, error)
          throw error
        }
        const payload = await parseErrorPayload(response.data)
        checkGeneration()
        const retryHeader = getHeader(response.headers, 'Retry-After')
        const retrySeconds = Number(retryHeader)
        const retryAt = retryHeader
          ? Number.isFinite(retrySeconds)
            ? Date.now() + Math.max(0, retrySeconds * 1000)
            : Date.parse(retryHeader)
          : undefined
        if (response.status === 429 && Number.isFinite(retryAt))
          this.limitedUntil.set(path, retryAt)
        const error = new ApiError(
          payload.message || messageFor(response.status),
          {
            status: response.status,
            code: payload.code,
            fields: payload.fields,
            retryAt: Number.isFinite(retryAt) ? retryAt : undefined,
            requestId: getHeader(response.headers, 'X-Request-ID') || undefined,
          },
        )
        if (access === 'protected')
          accessCoordinator?.requestFailed(path, error)
        throw error
      }
      if (response.status === 204) {
        checkGeneration()
        if (access === 'protected') accessCoordinator?.requestSucceeded(path)
        return returnResponse
          ? { data: null, status: response.status, headers: response.headers }
          : null
      }
      if (responseType === 'blob') {
        const disposition =
          getHeader(response.headers, 'Content-Disposition') || ''
        const match = disposition.match(/filename="([A-Za-z0-9._-]{1,200})"/)
        const result = {
          blob: await responseBlob(response.data),
          filename: match?.[1] || 'telechargement.csv',
        }
        checkGeneration()
        if (access === 'protected') accessCoordinator?.requestSucceeded(path)
        return result
      }
      let result
      try {
        result = parseJson(await responseText(response.data))
      } catch (error) {
        if (error?.name === 'AbortError') throw error
        throw new ApiError('Réponse du service invalide.', {
          kind: 'malformed',
        })
      }
      checkGeneration()
      if (access === 'protected') accessCoordinator?.requestSucceeded(path)
      return returnResponse
        ? { data: result, status: response.status, headers: response.headers }
        : result
    } finally {
      signal?.removeEventListener('abort', abortFromCaller)
      unregisterCleanup?.()
    }
  }

  auth(path, options) {
    const endpoint = ApiUrls.authentication[path]
    if (!endpoint) throw new Error(`Unknown authentication endpoint: ${path}`)
    return this.request(endpoint, {
      ...options,
      access: path === 'session' ? 'session' : 'public',
    })
  }

  download(path, options) {
    return this.request(path, { ...options, responseType: 'blob' })
  }

  list(resource, params = {}) {
    return async ({ signal } = {}) => {
      const path = `${resource.replace(/\/$/, '')}/`
      const search = new URLSearchParams({ limit: 60, ...params })
      const body = await this.request(`${path}?${search}`, { signal })
      if (body?.object !== 'list' || !Array.isArray(body.data))
        throw new ApiError('Réponse du service invalide.', {
          kind: 'malformed',
        })
      return Object.assign([...body.data], {
        object: body.object,
        count: body.count,
        next: body.next,
        previous: body.previous,
      })
    }
  }

  retrieve(resource, id = 'current', params = {}) {
    return async ({ signal } = {}) => {
      const path = `${resource.replace(/\/$/, '')}/${encodeURIComponent(id)}/`
      const search = new URLSearchParams(params)
      return this.request(`${path}${search.size ? `?${search}` : ''}`, {
        signal,
      })
    }
  }

  create(resource, data, options = {}) {
    return this.request(`${resource.replace(/\/$/, '')}/`, {
      ...options,
      method: 'POST',
      body: data,
      returnResponse: true,
    })
  }

  replace(resource, data, options = {}) {
    return this.request(`${resource.replace(/\/$/, '')}/`, {
      ...options,
      method: 'PUT',
      body: data,
      returnResponse: true,
    })
  }

  update(resource, data, id = 'current', options = {}) {
    return this.request(
      `${resource.replace(/\/$/, '')}/${encodeURIComponent(id)}/`,
      {
        ...options,
        method: 'PUT',
        body: data,
        returnResponse: true,
      },
    )
  }

  patch(resource, data, id = 'current', options = {}) {
    return this.request(
      `${resource.replace(/\/$/, '')}/${encodeURIComponent(id)}/`,
      {
        ...options,
        method: 'PATCH',
        body: data,
        returnResponse: true,
      },
    )
  }
}

export const api = new RestClient()
