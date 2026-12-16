import {
  Navigate,
  Routes,
  Route,
  BrowserRouter,
  useLocation,
} from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import AppShell from './components/layout/AppShell'
import Dashboard from './pages/Dashboard'
import Datasets from './pages/Datasets'
import DatasetDetail from './pages/DatasetDetail'
import AnalysisWorkspace from './pages/AnalysisWorkspace'
import History from './pages/History'
import SettingsPage from './pages/Settings'
import HelpDocumentationPage from './pages/HelpDocumentation'
import LoginPage from './pages/Login'
import RegisterPage from './pages/Register'

function AuthLoading() {
  return (
    <div
      role="status"
      className="flex min-h-dvh flex-col items-center justify-center gap-3 bg-canvas"
    >
      <div
        className="h-7 w-7 animate-spin rounded-full border-2 border-border border-b-primary"
        aria-hidden="true"
      />
      <span className="text-sm text-text-muted">Loading…</span>
    </div>
  )
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return <AuthLoading />
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return <>{children}</>
}

function GuestOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()

  if (loading) {
    return <AuthLoading />
  }

  if (user) {
    return <Navigate to="/dashboard" replace />
  }

  return <>{children}</>
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/login"
            element={
              <GuestOnly>
                <LoginPage />
              </GuestOnly>
            }
          />
          <Route
            path="/register"
            element={
              <GuestOnly>
                <RegisterPage />
              </GuestOnly>
            }
          />
          <Route
            element={
              <RequireAuth>
                <AppShell />
              </RequireAuth>
            }
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="datasets" element={<Datasets />} />
            <Route path="datasets/:datasetId" element={<DatasetDetail />} />
            <Route
              path="datasets/:datasetId/analysis"
              element={<AnalysisWorkspace />}
            />
            <Route path="history" element={<History />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="help" element={<HelpDocumentationPage />} />
            <Route path="*" element={<Navigate to="dashboard" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
