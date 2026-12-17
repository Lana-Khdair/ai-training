
import { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  Button,
  Chip,
  Alert,
  CircularProgress,
  Divider,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Stack,
} from "@mui/material";

import RefreshIcon from "@mui/icons-material/Refresh";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";

import api from "../../services/api";

function AdminTablesPage() {
  const [tables, setTables] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedTable, setSelectedTable] = useState(null);
  const [visits, setVisits] = useState([]);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState("");
  const [completingId, setCompletingId] = useState(null);

  const loadTables = async (silent = false) => {
  if (!silent) setLoading(true);
    setError("");

    try {
      const { data } = await api.get("/admin/tables");
      setTables(data);
      return data;
    } catch (err) {
      setError("Unable to load tables.");
      return null;
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  loadTables();

  if (selectedTable || completingId !== null) return;

  const interval = setInterval(() => {
    loadTables(true);
  }, 5000);

  return () => clearInterval(interval);
}, [selectedTable?.table_id, completingId]);

  const openTable = async (table) => {
    setSelectedTable(table);
    setVisits([]);
    setDetailsError("");
    setDetailsLoading(true);

    try {
      const results = await Promise.all(
        table.active_visits.map((visit) =>
          api.get(`/admin/visits/${visit.visit_id}`)
        )
      );

      setVisits(results.map((result) => result.data));
    } catch (err) {
      setDetailsError("Unable to load visit details.");
    } finally {
      setDetailsLoading(false);
    }
  };

  const completeVisit = async (visitId) => {
    const confirmed = window.confirm(
      "End this customer's visit? Make sure the customer has finished and left."
    );

    if (!confirmed) return;

    setCompletingId(visitId);
    setDetailsError("");

    try {
      await api.patch(
        `/admin/visits/${visitId}/complete`
      );

      setVisits((previous) =>
        previous.filter(
          (visit) => visit.visit_id !== visitId
        )
      );

      setSelectedTable((previous) => ({
        ...previous,
        active_visits: previous.active_visits.filter(
          (visit) => visit.visit_id !== visitId
        ),
      }));

      await loadTables();
    } catch (err) {
      setDetailsError(
        err.response?.data?.detail ||
          "Unable to complete the visit."
      );
    } finally {
      setCompletingId(null);
    }
  };

  const activeCount = tables.filter(
    (table) => table.status === "active"
  ).length;

  const availableCount = tables.length - activeCount;

  const stats = [
    {
      label: "Total tables",
      value: tables.length,
      color: "text.primary",
    },
    {
      label: "Available",
      value: availableCount,
      color: "success.main",
    },
    {
      label: "Active",
      value: activeCount,
      color: "primary.main",
    },
  ];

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
            Restaurant Tables
          </Typography>

          <Typography color="text.secondary">
            Monitor tables and manage customer visits.
          </Typography>
        </Box>

        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={() => loadTables()}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {/* Statistics */}
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
          gap: { xs: 1, sm: 2 },
          mb: 3,
        }}
      >
        {stats.map((stat) => (
          <Paper
            key={stat.label}
            variant="outlined"
            sx={{
              p: { xs: 1.5, sm: 3 },
              borderRadius: 3,
            }}
          >
            <Typography color="text.secondary">
              {stat.label}
            </Typography>

            <Typography
              variant="h4"
              fontWeight={700}
              color={stat.color}
            >
              {stat.value}
            </Typography>
          </Paper>
        ))}
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {/* Tables grid */}
      {loading ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CircularProgress />
        </Box>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: {
              xs: "repeat(2, minmax(0, 1fr))",
              sm: "repeat(3, minmax(0, 1fr))",
              lg: "repeat(4, minmax(0, 1fr))",
            },
            gap: 2,
          }}
        >
          {tables.map((table) => {
            const isActive = table.status === "active";

            return (
              <Paper
                key={table.table_id}
                component="button"
                type="button"
                variant="outlined"
                onClick={() => openTable(table)}
                sx={{
                  p: 3,
                  borderRadius: 3,
                  cursor: "pointer",
                  textAlign: "center",
                  fontFamily: "inherit",
                  borderColor: isActive
                    ? "primary.main"
                    : "divider",
                  transition: "0.2s",

                  "&:hover": {
                    boxShadow: 3,
                    transform: "translateY(-2px)",
                  },
                }}
              >
                <TableRestaurantIcon
                  color={isActive ? "primary" : "success"}
                  sx={{ fontSize: 48, mb: 1 }}
                />

                <Typography
                  variant="h6"
                  fontWeight={600}
                >
                  Table{" "}
                  {String(table.table_number).padStart(2, "0")}
                </Typography>

                <Chip
                  label={isActive ? "Active" : "Available"}
                  color={isActive ? "warning" : "success"}
                  size="small"
                  sx={{ my: 1 }}
                />

                <Typography
                  variant="body2"
                  color="text.secondary"
                >
                  {table.active_visits.length} active visits
                </Typography>
              </Paper>
            );
          })}
        </Box>
      )}

      {/* Table details dialog */}
      <Dialog
        open={Boolean(selectedTable)}
        onClose={() => {
          if (!detailsLoading && completingId === null) {
            setSelectedTable(null);
          }
        }}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle fontWeight={700}>
          Table{" "}
          {String(
            selectedTable?.table_number || ""
          ).padStart(2, "0")}
        </DialogTitle>

        <DialogContent dividers>
          {detailsError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {detailsError}
            </Alert>
          )}

          {detailsLoading ? (
            <Box sx={{ textAlign: "center", py: 4 }}>
              <CircularProgress />
            </Box>
          ) : visits.length === 0 ? (
            !detailsError && (
              <Alert severity="success">
                No active visits at this table.
              </Alert>
            )
          ) : (
            <Stack spacing={2}>
              {visits.map((visit) => {
                const hasUnfinishedOrders =
                  visit.orders.some((order) =>
                    ["pending", "preparing"].includes(
                      order.status
                    )
                  );

                return (
                  <Paper
                    key={visit.visit_id}
                    variant="outlined"
                    sx={{ p: 2, borderRadius: 3 }}
                  >
                    <Typography fontWeight={600}>
                      Customer #{visit.customer_id}
                    </Typography>

                    <Typography
                      variant="caption"
                      color="text.secondary"
                    >
                      Started:{" "}
                      {new Date(
                        visit.started_at * 1000
                      ).toLocaleString()}
                    </Typography>

                    <Divider sx={{ my: 2 }} />

                    <Typography
                      fontWeight={600}
                      sx={{ mb: 1 }}
                    >
                      Orders ({visit.orders.length})
                    </Typography>

                    {visit.orders.length === 0 && (
                      <Typography color="text.secondary">
                        No orders yet.
                      </Typography>
                    )}

                    {visit.orders.map((order) => (
                      <Box
                        key={order.order_id}
                        sx={{
                          bgcolor: "background.default",
                          p: 1.5,
                          mb: 1,
                          borderRadius: 2,
                        }}
                      >
                        <Box
                          sx={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            gap: 1,
                            mb: 1,
                          }}
                        >
                          <Typography fontWeight={500}>
                            Order #{order.order_id}
                          </Typography>

                          <Chip
                            label={order.status}
                            size="small"
                            sx={{
                              textTransform: "capitalize",
                            }}
                          />
                        </Box>

                        {order.items.map((item) => (
                          <Typography
                            key={item.order_item_id}
                            variant="body2"
                            color="text.secondary"
                          >
                            {item.quantity} × {item.item_name}
                          </Typography>
                        ))}

                        <Typography
                          fontWeight={600}
                          sx={{ mt: 1 }}
                        >
                          ${order.total_amount.toFixed(2)}
                        </Typography>
                      </Box>
                    ))}

                    {visit.pending_requests.length > 0 && (
                      <Alert
                        severity="warning"
                        icon={<NotificationsNoneIcon />}
                        sx={{ mt: 2 }}
                      >
                        Pending waiter assistance request
                      </Alert>
                    )}

                    <Divider sx={{ my: 2 }} />

                    <Box
                      sx={{
                        display: "flex",
                        justifyContent: "space-between",
                        mb: 2,
                      }}
                    >
                      <Typography fontWeight={600}>
                        Total amount
                      </Typography>

                      <Typography
                        fontWeight={700}
                        color="primary.main"
                      >
                        ${visit.total_amount.toFixed(2)}
                      </Typography>
                    </Box>

                    {hasUnfinishedOrders && (
                      <Typography
                        variant="body2"
                        color="warning.dark"
                        sx={{ mb: 1 }}
                      >
                        Complete or cancel unfinished
                        orders before ending this visit.
                      </Typography>
                    )}

                    <Button
                      variant="outlined"
                      color="error"
                      fullWidth
                      disabled={
                        hasUnfinishedOrders ||
                        completingId !== null
                      }
                      onClick={() =>
                        completeVisit(visit.visit_id)
                      }
                    >
                      {completingId === visit.visit_id
                        ? "Ending visit..."
                        : "End Visit"}
                    </Button>
                  </Paper>
                );
              })}
            </Stack>
          )}
        </DialogContent>

        <DialogActions>
          <Button
            onClick={() => setSelectedTable(null)}
            disabled={
              detailsLoading || completingId !== null
            }
          >
            Close
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default AdminTablesPage;
