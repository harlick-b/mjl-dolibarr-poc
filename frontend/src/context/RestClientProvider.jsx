import { api } from '@/helpers/RestClient'
import { RestClientContext } from './RestClientContext'

export function RestClientProvider({ children, client = api }) {
  return (
    <RestClientContext.Provider value={{ api: client }}>
      {children}
    </RestClientContext.Provider>
  )
}
