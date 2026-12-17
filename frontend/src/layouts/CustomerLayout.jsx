import { useLocation, useNavigate, Outlet, Navigate } from "react-router-dom";
import Badge from "@mui/material/Badge";
import { useCart } from "../context/CartContext";
import { useEffect, useState } from "react";
import Chatbot from "../components/Chatbot";
import api from "../services/api";
import servioLogo from "../assets/servio-logo.png";
import servioIcon from "../assets/servio-icon.png";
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
    Snackbar,
Alert,
Tooltip,
} from "@mui/material";

import RestaurantMenuIcon from "@mui/icons-material/RestaurantMenu";
import ShoppingCartOutlinedIcon from "@mui/icons-material/ShoppingCartOutlined";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";

function CustomerLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { cartCount } = useCart();
  const [chatOpen, setChatOpen] = useState(false);
  const [callingWaiter, setCallingWaiter] = useState(false);
const [notification, setNotification] = useState(null);

const handleCallWaiter = async () => {
  if (callingWaiter) return;

  setCallingWaiter(true);

  try {
    await api.post("/service-requests");

    setNotification({
      severity: "success",
      message: "Your waiter request has been sent!",
    });
  } catch (error) {
    setNotification({
      severity: "error",
      message: "Unable to call a waiter. Please try again.",
    });
  } finally {
    setCallingWaiter(false);
  }
};
  const customer = JSON.parse(
    sessionStorage.getItem("customer") || "null"
  );
  useEffect(() => {
  let active = true;
  let checking = false;

  const token = sessionStorage.getItem("customer_token");

  if (!token) return;

  const validateVisit = async () => {
    if (checking) return;

    checking = true;

    try {
      await api.get("/customer/me");

    } catch (err) {
      const status = err.response?.status;
      const detail = err.response?.data?.detail;

      if (
        active &&
        sessionStorage.getItem("customer_token") === token &&
        (
          status === 401 ||
          (status === 403 && detail === "Visit has ended")
        )
      ) {
        sessionStorage.removeItem("customer_token");
        sessionStorage.removeItem("customer");

        window.alert(
          status === 403
            ? "Your visit has ended. Thank you for visiting!"
            : "Your session has expired. Please scan the QR code again."
        );

        window.location.replace("/");
      }
    } finally {
      checking = false;
    }
  };

  validateVisit();

  const interval = setInterval(validateVisit, 10000);

  return () => {
    active = false;
    clearInterval(interval);
  };
}, []);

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
          <Box
  component="img"
  src={servioLogo}
  alt="Servio"
  sx={{
    height: 42,
    width: "auto",
    objectFit: "contain",
  }}
/>

          <Box sx={{ flexGrow: 1 }} />

          <Tooltip title="Call a waiter">
  <span>
    <IconButton
      aria-label="Call a waiter"
      color="primary"
      onClick={handleCallWaiter}
      disabled={callingWaiter}
    >
      <NotificationsNoneIcon />
    </IconButton>
  </span>
</Tooltip>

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
    aria-label="Open Servio chatbot"
    onClick={() => setChatOpen(true)}
    sx={{
      position: "fixed",
      bottom: 85,
      right: 20,
      zIndex: 1000,
      width: 60,
      height: 60,
      bgcolor: "#FFFFFF",
      border: "2px solid #FF781F",
      boxShadow: "0 6px 20px rgba(255,120,31,0.35)",
      transition: "transform 0.2s",

      "&:hover": {
        bgcolor: "#FFF5EB",
        transform: "scale(1.08)",
      },
    }}
  >
    <Box
      component="img"
      src={servioIcon}
      alt="Servio"
      sx={{
        width: 36,
        height: 36,
        objectFit: "contain",
      }}
    />
  </Fab>
)}

<Chatbot
  open={chatOpen}
  onClose={() => setChatOpen(false)}
/>
        <Snackbar
  open={Boolean(notification)}
  autoHideDuration={4000}
  onClose={() => setNotification(null)}
  anchorOrigin={{
    vertical: "top",
    horizontal: "center",
  }}
>
  <Alert
    severity={notification?.severity || "success"}
    onClose={() => setNotification(null)}
    variant="filled"
  >
    {notification?.message}
  </Alert>
</Snackbar>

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