import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes, Navigate } from 'react-router-dom'
import { RoleProvider, useRole } from './RoleContext'
import { Header } from './components'
import Landing from './Landing'
import ApplicationForm from './ApplicationForm'
import ApplicationDetails from './ApplicationDetails'
import './styles.css'

function App() {
  const { role } = useRole()
  return <>
    <Header />
    <main className="container" key={role}>
      <Routes>
        <Route path="/" element={<Landing/>}/>
        <Route path="/applications/new" element={<ApplicationForm/>}/>
        <Route path="/applications/:id/edit" element={<ApplicationForm/>}/>
        <Route path="/applications/:id" element={<ApplicationDetails/>}/>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </main>
    <footer className="footer">Maker-Checker POC <span>·</span> Local workflow demonstration</footer>
  </>
}

createRoot(document.getElementById('root')).render(<BrowserRouter><RoleProvider><App/></RoleProvider></BrowserRouter>)
