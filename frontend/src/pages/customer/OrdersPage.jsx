import { useEffect, useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";

import {
  Box,
  Typography,
  Card,
  Button,
  Chip,
  Tabs,
  Tab,
  Divider,
  Alert,
  CircularProgress,
  Stepper,
  Step,
  StepLabel,
} from "@mui/material";

import ReceiptLongOutlinedIcon from
  "@mui/icons-material/ReceiptLongOutlined";

import api from "../../services/api";

const statusConfig = {
  pending: {
    label: "Received",
    color: "warning",
    step: 0,
    message: "The restaurant has received your order.",
  },

  preparing: {
    label: "Preparing",
    color: "warning",
    step: 1,
    message: "The kitchen is preparing your meal.",
  },

  served: {
    label: "Served",
    color: "success",
    step: 2,
    message: "Your meal has been served. Enjoy!",
  },

  cancelled: {
    label: "Cancelled",
    color: "error",
    message: "This order has been cancelled.",
  },
};

function OrderCard({ order, showTracking }) {
  const status = statusConfig[order.status] || {
    label: order.status,
    color: "default",
    message: "",
  };

  const orderDate = new Date(
    order.created_at * 1000
  ).toLocaleString();

  return (
    <Card
      sx={{
        p: { xs: 2, sm: 3 },
        border: "1px solid #F2EAE2",
      }}
    >
      {/* Order header */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: 1,
          mb: 2,
        }}
      >
        <Box>
          <Typography variant="h6" fontWeight={700}>
            Order #{order.order_id}
          </Typography>

          <Typography
            variant="caption"
            color="text.secondary"
          >
            {orderDate}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
          >
            Table {String(order.table_number).padStart(2, "0")}
          </Typography>
        </Box>

        <Chip
          label={status.label}
          color={status.color}
          size="small"
          sx={{ fontWeight: 600 }}
        />
      </Box>

      <Divider sx={{ mb: 2 }} />

      {/* Ordered items */}
      {order.items.map((item, index) => (
        <Box
          key={item.order_item_id || index}
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 2,
            mb: 2,
          }}
        >
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography fontWeight={600}>
              {item.quantity} × {item.item_name}
            </Typography>

            {item.modifiers?.length > 0 && (
              <Typography
                variant="body2"
                color="text.secondary"
              >
                {item.modifiers
                  .map((modifier) => modifier.option_name)
                  .join(", ")}
              </Typography>
            )}

            {item.notes && (
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{
                  fontStyle: "italic",
                  overflowWrap: "anywhere",
                }}
              >
                Note: {item.notes}
              </Typography>
            )}
          </Box>

          <Typography
            fontWeight={600}
            sx={{ flexShrink: 0 }}
          >
            ${(
              item.unit_price * item.quantity
            ).toFixed(2)}
          </Typography>
        </Box>
      ))}

      {/* Order tracking */}
      {showTracking && (
        <>
          <Divider sx={{ my: 2 }} />

          {order.status !== "cancelled" &&
            status.step !== undefined && (
              <Stepper
                alternativeLabel
                activeStep={
                  order.status === "served"
                    ? 3
                    : status.step
                }
                sx={{
                  my: 3,

                  "& .MuiStepLabel-label": {
                    fontSize: "0.75rem",
                  },

                  "& .MuiStepIcon-root.Mui-active": {
                    color: "primary.main",
                  },

                  "& .MuiStepIcon-root.Mui-completed": {
                    color: "primary.main",
                  },
                }}
              >
                {["Received", "Preparing", "Served"].map(
                  (label) => (
                    <Step key={label}>
                      <StepLabel>{label}</StepLabel>
                    </Step>
                  )
                )}
              </Stepper>
            )}

          {status.message && (
            <Alert
              severity={
                order.status === "cancelled"
                  ? "error"
                  : order.status === "served"
                    ? "success"
                    : "info"
              }
              sx={{
                borderRadius: "14px",
                mb: 2,
              }}
            >
              {status.message}
            </Alert>
          )}
        </>
      )}

      <Divider sx={{ my: 2 }} />

      {/* Total */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <Typography fontWeight={600}>
          Total
        </Typography>

        <Typography
          variant="h6"
          fontWeight={700}
          sx={{ color: "#C95000" }}
        >
          ${order.total_amount.toFixed(2)}
        </Typography>
      </Box>
    </Card>
  );
}

function OrdersPage() {
  const navigate = useNavigate();
  const location = useLocation();

  const [tab, setTab] = useState("current");
  const [orders, setOrders] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [success, setSuccess] = useState(
    Boolean(location.state?.orderPlaced)
  );

  useEffect(() => {
    let active = true;
    let fetching = false;

    setLoading(true);
    setOrders([]);
    setError("");

    const fetchOrders = async () => {
      if (fetching) return;

      fetching = true;

      try {
        const endpoint =
          tab === "current"
            ? "/orders/current"
            : "/orders/history";

        const response = await api.get(endpoint);

        if (active) {
          setOrders(response.data);
          setError("");
        }
      } catch (err) {
        if (active) {
          const detail = err.response?.data?.detail;

          setError(
            typeof detail === "string"
              ? detail
              : "Unable to load your orders."
          );
        }
      } finally {
        fetching = false;

        if (active) {
          setLoading(false);
        }
      }
    };

    fetchOrders();

    // Automatically refresh current orders
    const interval =
      tab === "current"
        ? setInterval(fetchOrders, 10000)
        : null;

    return () => {
      active = false;

      if (interval) {
        clearInterval(interval);
      }
    };
  }, [tab]);

  const sortedOrders = [...orders].sort(
    (a, b) => b.created_at - a.created_at
  );

  return (
    <Box>
      <Typography variant="h4" sx={{ mb: 1 }}>
        My Orders
      </Typography>

      <Typography
        color="text.secondary"
        sx={{ mb: 3 }}
      >
        Track your meals and explore your past orders.
      </Typography>

      {success && (
        <Alert
          severity="success"
          onClose={() => setSuccess(false)}
          sx={{ mb: 3 }}
        >
          Your order has been placed successfully!
        </Alert>
      )}

      {/* Current and past orders tabs */}
      <Box
        sx={{
          bgcolor: "background.paper",
          borderRadius: "30px",
          p: 0.5,
          mb: 3,
          border: "1px solid #F2EAE2",
        }}
      >
        <Tabs
          value={tab}
          onChange={(_, value) => setTab(value)}
          variant="fullWidth"
          sx={{
            minHeight: 44,

            "& .MuiTabs-indicator": {
              display: "none",
            },

            "& .MuiTab-root": {
              minHeight: 44,
              borderRadius: "24px",
              textTransform: "none",
              fontWeight: 500,
            },

            "& .MuiTab-root.Mui-selected": {
              bgcolor: "primary.main",
              color: "primary.contrastText",
              fontWeight: 600,
            },
          }}
        >
          <Tab
            label="Current visit"
            value="current"
          />

          <Tab
            label="Past orders"
            value="history"
          />
        </Tabs>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {loading ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CircularProgress />
        </Box>
      ) : sortedOrders.length === 0 && !error ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <Box
            sx={{
              width: 90,
              height: 90,
              borderRadius: "50%",
              bgcolor: "secondary.main",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              mx: "auto",
              mb: 3,
            }}
          >
            <ReceiptLongOutlinedIcon
              sx={{
                fontSize: 44,
                color: "primary.dark",
              }}
            />
          </Box>

          <Typography variant="h5" sx={{ mb: 1 }}>
            {tab === "current"
              ? "No orders yet"
              : "No past orders"}
          </Typography>

          <Typography
            color="text.secondary"
            sx={{ mb: 3 }}
          >
            {tab === "current"
              ? "Your orders will appear here."
              : "Your previous visits will appear here."}
          </Typography>

          <Button
            variant="contained"
            onClick={() => navigate("/menu")}
          >
            Explore menu
          </Button>
        </Box>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: {
              xs: "1fr",
              md: "repeat(2, minmax(0, 1fr))",
            },
            gap: 2,
            alignItems: "start",
          }}
        >
          {sortedOrders.map((order) => (
            <OrderCard
              key={order.order_id}
              order={order}
              showTracking={tab === "current"}
            />
          ))}
        </Box>
      )}

    </Box>
  );
}

export default OrdersPage;