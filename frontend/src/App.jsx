import { Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/layout/AppShell'
import Dashboard from './pages/Dashboard'
import NewApplication from './pages/NewApplication'
import History from './pages/History'
import Profile from './pages/Profile'
import Review from './pages/Review'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Signup from './pages/Signup'
import GmailOAuthCallback from './pages/GmailOAuthCallback'
import Explore from './pages/Explore'
import ExploreDetail from './pages/ExploreDetail'
import Settings from './pages/Settings'
import ProtectedRoute from './components/layout/ProtectedRoute'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/explore" element={<Explore />} />
        <Route path="/explore/:jobId" element={<ExploreDetail />} />
        <Route path="/apply/new" element={<NewApplication />} />
        <Route path="/apply/:threadId" element={<Review />} />
        <Route path="/history" element={<History />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/oauth/gmail" element={<GmailOAuthCallback />} />
        <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  )
}
