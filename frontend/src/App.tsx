import { Navigate, Routes, Route, BrowserRouter } from 'react-router-dom'
import AppShell from './components/layout/AppShell'
import Dashboard from './pages/Dashboard'
import Datasets from './pages/Datasets'
import DatasetDetail from './pages/DatasetDetail'
import AnalysisWorkspace from './pages/AnalysisWorkspace'
import History from './pages/History'
import SettingsPage from './pages/Settings'
import HelpDocumentationPage from './pages/HelpDocumentation'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route element={<AppShell />}>
          <Route index element={<Dashboard />} />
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
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
