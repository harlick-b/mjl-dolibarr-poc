import { useContext } from 'react'
import { RestClientContext } from '@/context/RestClientContext'

export default function useAPI() {
  const value = useContext(RestClientContext)
  if (!value) throw new Error('useAPI must be used inside RestClientProvider')
  return value
}
