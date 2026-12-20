import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import ProtectedRoute from "@/components/auth/ProtectedRoute";
import Dashboard from "@/pages/Dashboard";
import CustomerDashboard from "@/pages/CustomerDashboard";
import Login from "@/pages/login";
import AdminCustomers from "@/pages/AdminCustomers";
import Enrollment from "@/pages/Enrollment";
import FaceRecognition from "@/pages/FaceRecognition";
import ProductRecognition from "@/pages/ProductRecognition";
import Visits from "@/pages/Visits";
import Reviews from "@/pages/Reviews";
import Settings from "@/pages/Settings";
import Analytics from "@/pages/Analytics";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          element={
            <ProtectedRoute allowedRoles={["ADMIN"]}>
              <AppShell />
            </ProtectedRoute>
          }
        >
          <Route path="/admin/dashboard" element={<Dashboard />} />
          <Route path="/admin/customers" element={<AdminCustomers />} />
          <Route path="/enrollment" element={<Enrollment />} />
          <Route path="/recognition" element={<FaceRecognition />} />
          <Route path="/products" element={<ProductRecognition />} />
          <Route path="/visits" element={<Visits />} />
          <Route path="/reviews" element={<Reviews />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/analytics" element={<Analytics />} />
        </Route>
        <Route
          path="/customer/dashboard"
          element={
            <ProtectedRoute allowedRoles={["CUSTOMER"]}>
              <CustomerDashboard />
            </ProtectedRoute>
          }
        />
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;