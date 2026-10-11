/*
 * App routes.
 *   /login, /register, /login-success : public
 *   /dashboard                        : protected (any logged-in role)
 *   /                                 : send to /dashboard if logged in, else /login
 *
 * Only the auth screens exist in Phase 2.3. Issue/dashboard-with-data pages
 * come in later phases.
 */

import { Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './auth/ProtectedRoute'
import { useAuth } from './auth/AuthContext'
import Login from './pages/Login'
import Register from './pages/Register'
import LoginSuccess from './pages/LoginSuccess'
import Dashboard from './pages/Dashboard'

function RootRedirect() {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <div className="center-screen">Loading…</div>
  return <Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/login-success" element={<LoginSuccess />} />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      {/* Unknown URL -> back to the root redirect */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
