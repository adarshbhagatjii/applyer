import { Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell.tsx";
import Dashboard from "./pages/Dashboard";
import History from "./pages/History";
import NewApplication from "./pages/NewApplication";
import Profile from "./pages/Profile";
import Review from "./pages/Review";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Dashboard />} />
        <Route path="dashboard" element={<Navigate to="/" replace />} />
        <Route path="apply/new" element={<NewApplication />} />
        <Route path="apply/:threadId" element={<Review />} />
        <Route path="history" element={<History />} />
        <Route path="profile" element={<Profile />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
