import { Routes, Route, Navigate } from "react-router-dom";
import { Box, Typography } from "@mui/material";
import { CartProvider } from "./context/CartContext";
import WelcomePage from "./pages/customer/WelcomePage";
import MenuPage from "./pages/customer/MenuPage";
import CustomerLayout from "./layouts/CustomerLayout";
import CartPage from "./pages/customer/CartPage";
import OrdersPage from "./pages/customer/OrdersPage";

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
      <Route
        path="/"
        element={
          <Box sx={{ p: 4, textAlign: "center" }}>
            <Typography variant="h4">
              AI Waiter
            </Typography>

            <Typography sx={{ mt: 2 }}>
              Please scan your table's QR code to continue.
            </Typography>
          </Box>
        }
      />

      <Route
        path="/table/:qrToken"
        element={<WelcomePage />}
      />

      <Route
  element={
    <CartProvider>
      <CustomerLayout />
    </CartProvider>
  }
>
        <Route
          path="/menu"
          element={<MenuPage />}
        />

        <Route
  path="/cart"
  element={<CartPage />}
/>

        <Route
  path="/orders"
  element={<OrdersPage />}
/>
      </Route>

      <Route
        path="*"
        element={<Navigate to="/" replace />}
      />
    </Routes>
  );
}

export default App;