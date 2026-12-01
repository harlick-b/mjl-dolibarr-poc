import { useContext } from 'react'
import { UserContext } from '@/context/UserProvider'

export default function useGetUser() {
  const user = useContext(UserContext)
  if (!user) throw new Error('useGetUser must be used inside UserProvider')
  return user
}
