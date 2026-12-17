
import { useEffect, useState } from "react";
import {
  Outlet,
  Navigate,
  useNavigate,
  useLocation,
} from "react-router-dom";

import {
  Box,
  Typography,
  AppBar,
  Toolbar,
  Drawer,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Divider,
  IconButton,
  CircularProgress,
  Avatar,
  Alert,
  Button,
} from "@mui/material";

import RestaurantMenuIcon from "@mui/icons-material/RestaurantMenu";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import LogoutIcon from "@mui/icons-material/Logout";
import MenuIcon from "@mui/icons-material/Menu";

import api from "../services/api";

const drawerWidth = 250;

const navigation = [
  {
    label: "Orders",
    path: "/admin/orders",
    icon: <ReceiptLongOutlinedIcon />,
  },
  {
    label: "Tables",
    path: "/admin/tables",
    icon: <TableRestaurantIcon />,
  },
  {
    label: "Waiter Requests",
    path: "/admin/requests",
    icon: <NotificationsNoneIcon />,
  },
];

function AdminLayout() {
  const navigate = useNavigate();
  const location = useLocation();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [authorized, setAuthorized] = useState(false);
  const [error, setError] = useState("");

  const token = sessionStorage.getItem("admin_token");

  useEffect(() => {
    if (!token) {
      setCheckingAuth(false);
      return;
    }

    api.get("/admin/me")
      .then(() => {
        setAuthorized(true);
      })
      .catch((err) => {
        if ([401, 403].includes(err.response?.status)) {
          sessionStorage.removeItem("admin_token");
          navigate("/admin/login", { replace: true });
        } else {
          setError("Unable to connect to the server.");
        }
      })
      .finally(() => {
        setCheckingAuth(false);
      });
  }, [token, navigate]);

  const handleLogout = () => {
    sessionStorage.removeItem("admin_token");
    navigate("/admin/login", { replace: true });
  };

  if (!token) {
    return <Navigate to="/admin/login" replace />;
  }

  if (checkingAuth) {
    return (
      <Box
        sx={{
          minHeight: "100dvh",
          display: "grid",
          placeItems: "center",
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 4 }}>
        <Alert severity="error">{error}</Alert>

        <Button onClick={() => window.location.reload()}>
          Retry
        </Button>
      </Box>
    );
  }

  if (!authorized) {
    return <Navigate to="/admin/login" replace />;
  }

  const currentPage = navigation.find(
    (item) => item.path === location.pathname
  );

  const sidebar = (
    <Box
      sx={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box sx={{ p: 3 }}>
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1,
          }}
        >
          <RestaurantMenuIcon color="primary" />

          <Typography variant="h6" fontWeight={700}>
            AI Waiter
          </Typography>
        </Box>

        <Typography
          variant="caption"
          color="text.secondary"
        >
          Restaurant Management
        </Typography>
      </Box>

      <Divider />

      <List sx={{ px: 2, py: 3 }}>
        {navigation.map((item) => (
          <ListItemButton
            key={item.path}
            selected={location.pathname === item.path}
            onClick={() => {
              navigate(item.path);
              setMobileOpen(false);
            }}
            sx={{
              borderRadius: 2,
              mb: 1,

              "&.Mui-selected": {
                bgcolor: "#FFE4CC",
                color: "primary.main",

                "& .MuiListItemIcon-root": {
                  color: "primary.main",
                },
              },

              "&.Mui-selected:hover": {
                bgcolor: "#FFD7B5",
              },
            }}
          >
            <ListItemIcon sx={{ minWidth: 40 }}>
              {item.icon}
            </ListItemIcon>

            <ListItemText primary={item.label} />
          </ListItemButton>
        ))}
      </List>

      <Box sx={{ flexGrow: 1 }} />

      <Divider />

      <List sx={{ p: 2 }}>
        <ListItemButton
          onClick={handleLogout}
          sx={{ borderRadius: 2 }}
        >
          <ListItemIcon sx={{ minWidth: 40 }}>
            <LogoutIcon />
          </ListItemIcon>

          <ListItemText primary="Logout" />
        </ListItemButton>
      </List>
    </Box>
  );

  return (
    <Box
      sx={{
        display: "flex",
        minHeight: "100dvh",
        bgcolor: "#F8F9FC",
      }}
    >
      {/* Desktop sidebar */}
      <Drawer
        variant="permanent"
        sx={{
          display: { xs: "none", md: "block" },
          width: drawerWidth,
          flexShrink: 0,

          "& .MuiDrawer-paper": {
            width: drawerWidth,
            boxSizing: "border-box",
          },
        }}
      >
        {sidebar}
      </Drawer>

      {/* Mobile sidebar */}
      <Drawer
        variant="temporary"
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        sx={{
          display: { xs: "block", md: "none" },

          "& .MuiDrawer-paper": {
            width: drawerWidth,
          },
        }}
      >
        {sidebar}
      </Drawer>

      {/* Main content */}
      <Box sx={{ flexGrow: 1, minWidth: 0 }}>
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
          <Toolbar sx={{ gap: 2 }}>
            <IconButton
              aria-label="Open navigation"
              onClick={() => setMobileOpen(true)}
              sx={{ display: { md: "none" } }}
            >
              <MenuIcon />
            </IconButton>

            <Typography variant="h6" fontWeight={600}>
              {currentPage?.label || "Dashboard"}
            </Typography>

            <Box sx={{ flexGrow: 1 }} />

            <Avatar
              sx={{
                bgcolor: "primary.main",
                width: 36,
                height: 36,
              }}
            >
              A
            </Avatar>

            <Typography fontWeight={500}>
              Admin
            </Typography>
          </Toolbar>
        </AppBar>

        <Box sx={{ p: { xs: 2, md: 3 } }}>
          <Outlet />
        </Box>
      </Box>
    </Box>
  );
}

export default AdminLayout;
