import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import './App.css'
import DashboardPage from './pages/Dashboard'
import LivePage from './pages/Live'
import SettingsPage from './pages/Settings'

const App = () => {
  return (
    <BrowserRouter>
      <div className="app-shell">
        <header className="topbar">
          <div className="brand">
            <span className="dot" />
            <span>Small Object Demo</span>
          </div>
          <nav className="nav-links">
            <Link to="/">Dashboard</Link>
            <Link to="/settings">Settings</Link>
          </nav>
        </header>

        <main className="content">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/live/:sessionId" element={<LivePage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
