/* eslint-disable react-refresh/only-export-components -- provider exports its context for the standard user hook. */
import { createContext } from 'react'
import { useQuery } from '@tanstack/react-query'
import { sessionQuery } from '@/hooks/sessionQuery'
import { authorization } from '@/helpers/userRoles'

export const UserContext = createContext(null)

// Query owns server state. This context shares its observer and derived role
// facts; the access coordinator remains the only session-transition authority.
export default function UserProvider({ children }) {
  const session = useQuery(sessionQuery)
  const roleState = authorization(session.data)
  const value = {
    ...session,
    ...roleState,
  }
  return <UserContext.Provider value={value}>{children}</UserContext.Provider>
}
