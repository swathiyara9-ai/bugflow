/*
 * App routes.
 *   /login, /register, /login-success : public
 *   /dashboard, /issues...            : protected, inside the shared Layout
 *                                       (sidebar + top bar; Phase 3.3)
 *   Phase 4.2/4.4 added: /projects (all), /users + /database (ADMIN),
 *   /reports (ADMIN, PM), /my-issues (DEVELOPER), /reported-issues and
 *   /my-tests (TESTER), /coming-soon (Sprints / Comments / Settings).
 *   A wrong role sees the existing "not allowed" page (RoleRoute).
 *   /                                 : send to /dashboard if logged in, else /login
 */

import { Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './auth/ProtectedRoute'
import RoleRoute from './auth/RoleRoute'
import { useAuth } from './auth/AuthContext'
import ErrorBoundary from './components/ErrorBoundary'
import Layout from './components/Layout'
import Login from './pages/Login'
import Register from './pages/Register'
import LoginSuccess from './pages/LoginSuccess'
import Dashboard from './pages/Dashboard'
import Issues from './pages/Issues'
import IssueForm from './pages/IssueForm'
import IssueDetails from './pages/IssueDetails'
import Projects from './pages/Projects'
import Users from './pages/Users'
import MyIssues from './pages/MyIssues'
import ReportedIssues from './pages/ReportedIssues'
import MyTests from './pages/MyTests'
import Reports from './pages/Reports'
import Database from './pages/Database'
import ComingSoon from './pages/ComingSoon'
import Sprints from './pages/Sprints'
import SprintDetail from './pages/SprintDetail'
import Backlog from './pages/Backlog'
import Settings from './pages/Settings'

function RootRedirect() {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <div className="center-screen">Loading…</div>
  return <Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />
}

// Phase 3.3 bug 6: /issues/new is only for ADMIN, PM and TESTER. Anyone else
// (a DEVELOPER typing the URL) gets the clear "not allowed" page, never a
// blank screen. The API would answer 403 on the POST too (real security).
function CreateIssueRoute() {
  return (
    <RoleRoute roles={['ADMIN', 'PROJECT_MANAGER', 'TESTER']}>
      <IssueForm mode="new" />
    </RoleRoute>
  )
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
          <Route path="/projects" element={<Projects />} />
          <Route
            path="/users"
            element={
              <RoleRoute roles={['ADMIN']}>
                <Users />
              </RoleRoute>
            }
          />
          <Route
            path="/reports"
            element={
              <RoleRoute roles={['ADMIN', 'PROJECT_MANAGER']}>
                <Reports />
              </RoleRoute>
            }
          />
          <Route
            path="/database"
            element={
              <RoleRoute roles={['ADMIN']}>
                <Database />
              </RoleRoute>
            }
          />
          <Route
            path="/my-issues"
            element={
              <RoleRoute roles={['DEVELOPER']}>
                <MyIssues />
              </RoleRoute>
            }
          />
          <Route
            path="/reported-issues"
            element={
              <RoleRoute roles={['TESTER']}>
                <ReportedIssues />
              </RoleRoute>
            }
          />
          <Route
            path="/my-tests"
            element={
              <RoleRoute roles={['TESTER']}>
                <MyTests />
              </RoleRoute>
            }
          />
          <Route path="/sprints" element={<Sprints />} />
          <Route path="/sprints/:id" element={<SprintDetail />} />
          <Route path="/backlog" element={<Backlog />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/coming-soon" element={<ComingSoon />} />
        </Route>
        {/* Unknown URL -> back to the root redirect */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  )
}
