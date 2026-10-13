/*
 * App routes.
 *   /login, /register, /login-success : public
 *   /dashboard, /issues...            : protected, inside the shared Layout
 *                                       (sidebar + top bar; Phase 3.3)
 *   /                                 : send to /dashboard if logged in, else /login
 */

import { Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './auth/ProtectedRoute'
import { useAuth } from './auth/AuthContext'
import ErrorBoundary from './components/ErrorBoundary'
import Layout from './components/Layout'
import NotAllowed from './components/NotAllowed'
import Login from './pages/Login'
import Register from './pages/Register'
import LoginSuccess from './pages/LoginSuccess'
import Dashboard from './pages/Dashboard'
import Issues from './pages/Issues'
import IssueForm from './pages/IssueForm'
import IssueDetails from './pages/IssueDetails'

function RootRedirect() {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <div className="center-screen">Loading…</div>
  return <Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />
}

// Phase 3.3 bug 6: /issues/new is only for ADMIN, PM and TESTER. Anyone else
// (a DEVELOPER typing the URL) gets the clear "not allowed" page, never a
// blank screen. The API would answer 403 on the POST too (real security).
function CreateIssueRoute() {
  const { user } = useAuth()
  const canCreate =
    user.role === 'ADMIN' || user.role === 'PROJECT_MANAGER' || user.role === 'TESTER'
  return canCreate ? <IssueForm mode="new" /> : <NotAllowed />
}

export default function App() {
  return (
    // ErrorBoundary (bug 1) wraps every route: if a page ever throws while
    // rendering, the user sees "Something went wrong" + Back, not a blank page.
    <ErrorBoundary>
      <Routes>
        <Route path="/" element={<RootRedirect />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/login-success" element={<LoginSuccess />} />
        {/* All logged-in pages share the sidebar + top bar layout. */}
        <Route
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/issues" element={<Issues />} />
          <Route path="/issues/new" element={<CreateIssueRoute />} />
          <Route path="/issues/:id" element={<IssueDetails />} />
          <Route path="/issues/:id/edit" element={<IssueForm mode="edit" />} />
        </Route>
        {/* Unknown URL -> back to the root redirect */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  )
}
