import { useLocation, useNavigate, Outlet, Navigate } from "react-router-dom";
import Badge from "@mui/material/Badge";
import { useCart } from "../context/CartContext";
import { useState } from "react";
import Chatbot from "../components/Chatbot";
import {
  AppBar,
  Toolbar,
  Box,
  Typography,
  IconButton,
  BottomNavigation,
  BottomNavigationAction,
  Paper,
  Fab,
  Container,
} from "@mui/material";

import RestaurantMenuIcon from "@mui/icons-material/RestaurantMenu";
import ShoppingCartOutlinedIcon from "@mui/icons-material/ShoppingCartOutlined";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import SmartToyOutlinedIcon from "@mui/icons-material/SmartToyOutlined";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";

function CustomerLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { cartCount } = useCart();
  const [chatOpen, setChatOpen] = useState(false);
  const customer = JSON.parse(
    sessionStorage.getItem("customer") || "null"
  );

  if (!customer || !sessionStorage.getItem("customer_token")) {
    return <Navigate to="/" replace />;
  }

  return (
    <Box sx={{ minHeight: "100dvh" }}>
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          bgcolor: "background.paper",
          color: "text.primary",
          borderBottom: "1px solid",
          borderColor: "divider",
        }}
      >
        <Toolbar sx={{ gap: 1 }}>
          <RestaurantMenuIcon color="primary" />

          <Typography variant="h6" fontWeight={700}>
            AI Waiter
          </Typography>

          <Box sx={{ flexGrow: 1 }} />

          <IconButton
            aria-label="Call a waiter"
            disabled
          >
            <NotificationsNoneIcon />
          </IconButton>

          <IconButton
  aria-label="Open cart"
  onClick={() => navigate("/cart")}
>
  <Badge
    badgeContent={cartCount}
    color="primary"
  >
    <ShoppingCartOutlinedIcon />
  </Badge>
</IconButton>
        </Toolbar>
      </AppBar>

      <Container
        maxWidth="lg"
        sx={{ pt: 2, pb: 18 }}
      >
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1,
            mb: 2,
          }}
        >
          <TableRestaurantIcon color="primary" />

          <Typography color="text.secondary">
            Table {String(customer.table_number).padStart(2, "0")}
          </Typography>
        </Box>

        <Outlet />
      </Container>

     {!chatOpen && (
  <Fab
    color="primary"
    aria-label="Open AI chatbot"
    onClick={() => setChatOpen(true)}
    sx={{
      position: "fixed",
      bottom: 85,
      right: 20,
      zIndex: 1000,
      width: 60,
      height: 60,
      boxShadow: "0 6px 20px rgba(255,120,31,0.35)",
      transition: "transform 0.2s",

      "&:hover": {
        transform: "scale(1.08)",
      },
    }}
  >
    <SmartToyOutlinedIcon sx={{ fontSize: 30 }} />
  </Fab>
)}

<Chatbot
  open={chatOpen}
  onClose={() => setChatOpen(false)}
/>

      <Paper
        elevation={4}
        sx={{
          position: "fixed",
          bottom: 0,
          left: 0,
          right: 0,
          zIndex: 1100,
        }}
      >
        <BottomNavigation
          showLabels
          value={location.pathname}
          onChange={(_, value) => navigate(value)}
        >
          <BottomNavigationAction
            label="Menu"
            value="/menu"
            icon={<RestaurantMenuIcon />}
          />

          <BottomNavigationAction
            label="Cart"
            value="/cart"
            icon={<ShoppingCartOutlinedIcon />}
          />

          <BottomNavigationAction
            label="Orders"
            value="/orders"
            icon={<ReceiptLongOutlinedIcon />}
          />
        </BottomNavigation>
      </Paper>
    </Box>
  );
}

export default CustomerLayout;