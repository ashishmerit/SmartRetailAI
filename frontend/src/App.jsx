import { lazy, Suspense } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import ProtectedRoute from "@/components/auth/ProtectedRoute";
import Login from "@/pages/login";
import ShopCatalog from "@/pages/ShopCatalog";

const Dashboard = lazy(() => import("@/pages/Dashboard"));
const CustomerDashboard = lazy(() => import("@/pages/CustomerDashboard"));
const AdminCustomers = lazy(() => import("@/pages/AdminCustomers"));
const Enrollment = lazy(() => import("@/pages/Enrollment"));
const FaceRecognition = lazy(() => import("@/pages/FaceRecognition"));
const ProductRecognition = lazy(() => import("@/pages/ProductRecognition"));
const Visits = lazy(() => import("@/pages/Visits"));
const Reviews = lazy(() => import("@/pages/Reviews"));
const Settings = lazy(() => import("@/pages/Settings"));
const Analytics = lazy(() => import("@/pages/Analytics"));
const AdminCatalog = lazy(() => import("@/pages/AdminCatalog"));

function App() {
  return (
    <BrowserRouter>
      <Suspense
        fallback={
          <main className="grid min-h-screen place-items-center text-sm text-muted-foreground">
            Loading SmartRetailAI…
          </main>
        }
      >
        <Routes>
          <Route path="/shop" element={<ShopCatalog />} />
          <Route path="/login" element={<Login />} />

          <Route
            element={
              <ProtectedRoute allowedRoles={["ADMIN"]}>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route path="/admin/dashboard" element={<Dashboard />} />
            <Route path="/admin/catalog" element={<AdminCatalog />} />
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

          <Route path="/" element={<Navigate to="/shop" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

export default App;
