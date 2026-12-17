
import { Routes, Route, Navigate } from "react-router-dom";
import { Box, Typography } from "@mui/material";
import { CartProvider } from "./context/CartContext";
import AdminLayout from "./layouts/AdminLayout";
import WelcomePage from "./pages/customer/WelcomePage";
import MenuPage from "./pages/customer/MenuPage";
import CustomerLayout from "./layouts/CustomerLayout";
import CartPage from "./pages/customer/CartPage";
import OrdersPage from "./pages/customer/OrdersPage";
import AdminLoginPage from "./pages/admin/AdminLoginPage";
import AdminOrdersPage from "./pages/admin/AdminOrdersPage";
import AdminRequestsPage from "./pages/admin/AdminRequestsPage";
import AdminTablesPage from "./pages/admin/AdminTablesPage";

function Placeholder({ title }) {
  return (
    <Box sx={{ textAlign: "center", py: 6 }}>
      <Typography variant="h4">
        {title}
      </Typography>

      <Typography color="text.secondary" sx={{ mt: 2 }}>
        Coming soon
      </Typography>
    </Box>
  );
}

function App() {
  return (
    <Routes>
      {/* Home */}
      <Route
        path="/"
        element={
          <Box sx={{ p: 4, textAlign: "center" }}>
            <Typography variant="h4">
              ServioServio
            </Typography>

            <Typography sx={{ mt: 2 }}>
              Please scan your table's QR code to continue.
            </Typography>
          </Box>
        }
      />

      {/* Customer login */}
      <Route
        path="/table/:qrToken"
        element={<WelcomePage />}
      />

      {/* Customer routes */}
      <Route
        element={
          <CartProvider>
            <CustomerLayout />
          </CartProvider>
        }
      >
        <Route path="/menu" element={<MenuPage />} />
        <Route path="/cart" element={<CartPage />} />
        <Route path="/orders" element={<OrdersPage />} />
      </Route>

      {/* Admin routes */}
<Route
  path="/admin"
  element={<Navigate to="/admin/orders" replace />}
/>

<Route
  path="/admin/login"
  element={<AdminLoginPage />}
/>

<Route element={<AdminLayout />}>
  <Route
  path="/admin/orders"
  element={<AdminOrdersPage />}
/>

  <Route
  path="/admin/tables"
  element={<AdminTablesPage />}
/>

  <Route
  path="/admin/requests"
  element={<AdminRequestsPage />}
/>
</Route>
      {/* Unknown routes */}
      <Route
        path="*"
        element={<Navigate to="/" replace />}
      />
    </Routes>
  );
}

export default App;
