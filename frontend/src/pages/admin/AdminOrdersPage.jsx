
import { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  Button,
  Chip,
  Stack,
  Divider,
  Alert,
  CircularProgress,
} from "@mui/material";

import RefreshIcon from "@mui/icons-material/Refresh";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";
import ReceiptLongOutlinedIcon from "@mui/icons-material/ReceiptLongOutlined";

import api from "../../services/api";

const statusColors = {
  pending: "warning",
  preparing: "info",
  served: "success",
  cancelled: "error",
};

const filters = [
  "all",
  "pending",
  "preparing",
  "served",
  "cancelled",
];

function AdminOrdersPage() {
  const [orders, setOrders] = useState([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState(null);
  const [error, setError] = useState("");

  const loadOrders = async (silent = false) => {
  if (!silent) setLoading(true);
    setError("");

    try {
      const { data } = await api.get("/admin/orders");
      setOrders(data);
    } catch (err) {
      setError("Unable to load orders.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  loadOrders();

  if (updatingId !== null) return;

  const interval = setInterval(() => {
    loadOrders(true);
  }, 5000);

  return () => clearInterval(interval);
}, [updatingId]);

  const updateStatus = async (orderId, status) => {
    if (status === "cancelled") {
      const confirmed = window.confirm(
        `Cancel order #${orderId}?`
      );

      if (!confirmed) return;
    }

    setUpdatingId(orderId);
    setError("");

    try {
      const { data } = await api.patch(
        `/admin/orders/${orderId}/status`,
        { status }
      );

      setOrders((previous) =>
        previous.map((order) =>
          order.order_id === orderId ? data : order
        )
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to update order status."
      );
    } finally {
      setUpdatingId(null);
    }
  };

  const filteredOrders = orders.filter(
    (order) =>
      filter === "all" || order.status === filter
  );

  const counts = {
    pending: orders.filter(
      (order) => order.status === "pending"
    ).length,

    preparing: orders.filter(
      (order) => order.status === "preparing"
    ).length,

    served: orders.filter(
      (order) => order.status === "served"
    ).length,
  };

  return (
    <Box>
      {/* Page header */}
      <Box
        sx={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 2,
          mb: 3,
        }}
      >
        <Box>
          <Typography variant="h5" fontWeight={700}>
            Manage Orders
          </Typography>

          <Typography color="text.secondary">
            View and manage restaurant orders.
          </Typography>
        </Box>

        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={() => loadOrders()}
          disabled={loading || updatingId !== null}
        >
          Refresh
        </Button>
      </Box>

      {/* Order statistics */}
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
          gap: { xs: 1, sm: 2 },
          mb: 3,
        }}
      >
        {["pending", "preparing", "served"].map((status) => (
          <Paper
            key={status}
            variant="outlined"
            sx={{
              p: { xs: 1.5, sm: 3 },
              borderRadius: 3,
            }}
          >
            <Typography
              color="text.secondary"
              sx={{ textTransform: "capitalize" }}
            >
              {status}
            </Typography>

            <Typography
              variant="h4"
              fontWeight={700}
              color={`${statusColors[status]}.main`}
            >
              {counts[status]}
            </Typography>
          </Paper>
        ))}
      </Box>

      {/* Status filters */}
      <Stack
        direction="row"
        spacing={1}
        sx={{ overflowX: "auto", pb: 1, mb: 2 }}
      >
        {filters.map((status) => (
          <Chip
            key={status}
            label={status}
            clickable
            color={filter === status ? "primary" : "default"}
            variant={filter === status ? "filled" : "outlined"}
            onClick={() => setFilter(status)}
            sx={{ textTransform: "capitalize" }}
          />
        ))}
      </Stack>

      {error && (
        <Alert
          severity="error"
          onClose={() => setError("")}
          sx={{ mb: 2 }}
        >
          {error}
        </Alert>
      )}

      {/* Loading state */}
      {loading ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CircularProgress />
        </Box>
      ) : filteredOrders.length === 0 ? (
        <Paper
          variant="outlined"
          sx={{ textAlign: "center", py: 6 }}
        >
          <ReceiptLongOutlinedIcon
            sx={{ fontSize: 48, color: "text.secondary" }}
          />

          <Typography color="text.secondary">
            No orders found.
          </Typography>
        </Paper>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: {
              xs: "1fr",
              lg: "repeat(2, minmax(0, 1fr))",
              xl: "repeat(3, minmax(0, 1fr))",
            },
            gap: 2,
            alignItems: "start",
          }}
        >
          {filteredOrders.map((order) => (
            <Paper
              key={order.order_id}
              variant="outlined"
              sx={{ p: 3, borderRadius: 3 }}
            >
              {/* Order header */}
              <Box
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 1,
                }}
              >
                <Box>
                  <Typography variant="h6" fontWeight={600}>
                    Order #{order.order_id}
                  </Typography>

                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    {new Date(
                      order.created_at * 1000
                    ).toLocaleString()}
                  </Typography>
                </Box>

                <Chip
                  label={order.status}
                  color={statusColors[order.status]}
                  size="small"
                  sx={{ textTransform: "capitalize" }}
                />
              </Box>

              {/* Table and source */}
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 1,
                  my: 2,
                }}
              >
                <TableRestaurantIcon color="primary" />

                <Typography fontWeight={600}>
                  Table {String(order.table_number).padStart(2, "0")}
                </Typography>

                <Box sx={{ flexGrow: 1 }} />

                <Typography
                  variant="caption"
                  color="text.secondary"
                  sx={{ textTransform: "capitalize" }}
                >
                  {order.source} order
                </Typography>
              </Box>

              <Divider />

              {/* Order items */}
              <Stack spacing={2} sx={{ py: 2 }}>
                {order.items.map((item) => (
                  <Box key={item.order_item_id}>
                    <Box
                      sx={{
                        display: "flex",
                        justifyContent: "space-between",
                        gap: 2,
                      }}
                    >
                      <Typography fontWeight={500}>
                        {item.quantity} × {item.item_name}
                      </Typography>

                      <Typography fontWeight={500}>
                        ${(item.unit_price * item.quantity).toFixed(2)}
                      </Typography>
                    </Box>

                    {item.modifiers?.map((modifier, index) => (
                      <Typography
                        key={index}
                        variant="body2"
                        color="text.secondary"
                      >
                        {modifier.group_name}: {modifier.option_name}
                      </Typography>
                    ))}

                    {item.notes && (
                      <Typography
                        variant="body2"
                        sx={{
                          mt: 0.5,
                          fontStyle: "italic",
                          color: "warning.dark",
                        }}
                      >
                        Note: {item.notes}
                      </Typography>
                    )}
                  </Box>
                ))}
              </Stack>

              <Divider />

              {/* Total */}
              <Box
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  py: 2,
                }}
              >
                <Typography fontWeight={600}>
                  Total
                </Typography>

                <Typography
                  variant="h6"
                  fontWeight={700}
                  color="primary.main"
                >
                  ${order.total_amount.toFixed(2)}
                </Typography>
              </Box>

              {/* Order actions */}
              {["pending", "preparing"].includes(
                order.status
              ) && (
                <Stack direction="row" spacing={1}>
                  <Button
                    variant="outlined"
                    color="error"
                    disabled={updatingId !== null}
                    onClick={() =>
                      updateStatus(order.order_id, "cancelled")
                    }
                  >
                    Cancel
                  </Button>

                  <Button
                    variant="contained"
                    fullWidth
                    disabled={updatingId !== null}
                    onClick={() =>
                      updateStatus(
                        order.order_id,
                        order.status === "pending"
                          ? "preparing"
                          : "served"
                      )
                    }
                  >
                    {order.status === "pending"
                      ? "Start preparing"
                      : "Mark served"}
                  </Button>
                </Stack>
              )}
            </Paper>
          ))}
        </Box>
      )}
    </Box>
  );
}

export default AdminOrdersPage;
