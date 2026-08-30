import { Navigate, Route, Routes } from "react-router-dom";
import { TOKEN_KEY } from "./api";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Conversations from "./pages/Conversations";
import Knowledge from "./pages/Knowledge";
import Pricing from "./pages/Pricing";
import Compliance from "./pages/Compliance";
import Users from "./pages/Users";

function Protected({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem(TOKEN_KEY);
  return token ? <>{children}</> : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="conversations" element={<Conversations />} />
        <Route path="knowledge" element={<Knowledge />} />
        <Route path="pricing" element={<Pricing />} />
        <Route path="compliance" element={<Compliance />} />
        <Route path="users" element={<Users />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
