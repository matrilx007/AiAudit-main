import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { ToastProvider } from './components/Toast'
import Layout from './components/Layout'
import DashboardPage from './pages/DashboardPage'
import CommandExecutionPage from './pages/CommandExecutionPage'
import ReportDetailPage from './pages/ReportDetailPage'

function App() {
  return (
    <ToastProvider>
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/command" element={<CommandExecutionPage />} />
            <Route path="/report/:filename" element={<ReportDetailPage />} />
          </Routes>
        </Layout>
      </Router>
    </ToastProvider>
  )
}

export default App