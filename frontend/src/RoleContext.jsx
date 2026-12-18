import React, { createContext, useContext, useState } from 'react'

const RoleContext = createContext(null)

export function RoleProvider({ children }) {
  const [role, setRole] = useState(() =>
    sessionStorage.getItem('maker-checker-role') === 'CHECKER' ? 'CHECKER' : 'MAKER'
  )
  function changeRole(value) {
    sessionStorage.setItem('maker-checker-role', value)
    setRole(value)
  }
  return <RoleContext.Provider value={{ role, changeRole }}>{children}</RoleContext.Provider>
}

export function useRole() {
  return useContext(RoleContext)
}
