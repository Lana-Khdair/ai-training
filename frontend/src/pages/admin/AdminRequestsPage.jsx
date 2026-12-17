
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
} from "@mui/material";

import RefreshIcon from "@mui/icons-material/Refresh";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import NotificationsActiveOutlinedIcon from "@mui/icons-material/NotificationsActiveOutlined";
import CheckCircleOutlineIcon from "@mui/icons-material/CheckCircleOutlined";

import api from "../../services/api";

function AdminRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [completingId, setCompletingId] = useState(null);
  const [error, setError] = useState("");

  const loadRequests = async (silent = false) => {
  if (!silent) setLoading(true);
    setError("");

    try {
      const { data } = await api.get(
        "/admin/service-requests"
      );

      setRequests(data);
    } catch (err) {
      setError("Unable to load waiter requests.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
  loadRequests();

  if (completingId !== null) return;

  const interval = setInterval(() => {
    loadRequests(true);
  }, 5000);

  return () => clearInterval(interval);
}, [completingId]);

  const completeRequest = async (requestId) => {
    setCompletingId(requestId);
    setError("");

    try {
      await api.patch(
        `/admin/service-requests/${requestId}/complete`
      );

      setRequests((previous) =>
        previous.filter(
          (request) => request.request_id !== requestId
        )
      );
    } catch (err) {
      setError("Unable to complete the request.");
    } finally {
      setCompletingId(null);
    }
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
            Waiter Requests
          </Typography>

          <Typography color="text.secondary">
            Manage customer assistance requests.
          </Typography>
        </Box>

        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
         onClick={() => loadRequests()}
          disabled={loading || completingId !== null}
        >
          Refresh
        </Button>
      </Box>

      {/* Pending requests count */}
      <Paper
        variant="outlined"
        sx={{
          p: 3,
          mb: 3,
          borderRadius: 3,
          display: "flex",
          alignItems: "center",
          gap: 2,
        }}
      >
        <Box
          sx={{
            bgcolor: "#FFE4CC",
            color: "primary.main",
            borderRadius: 3,
            p: 2,
            display: "flex",
          }}
        >
          <NotificationsActiveOutlinedIcon
            sx={{ fontSize: 32 }}
          />
        </Box>

        <Box>
          <Typography color="text.secondary">
            Pending requests
          </Typography>

          <Typography
            variant="h4"
            fontWeight={700}
            color="primary.main"
          >
            {requests.length}
          </Typography>
        </Box>
      </Paper>

      {error && (
        <Alert
          severity="error"
          onClose={() => setError("")}
          sx={{ mb: 2 }}
        >
          {error}
        </Alert>
      )}

      {/* Loading and empty states */}
      {loading ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CircularProgress />
        </Box>
      ) : requests.length === 0 ? (
        <Paper
          variant="outlined"
          sx={{
            textAlign: "center",
            py: 6,
            borderRadius: 3,
          }}
        >
          <CheckCircleOutlineIcon
            color="success"
            sx={{ fontSize: 48, mb: 1 }}
          />

          <Typography variant="h6" fontWeight={600}>
            All caught up!
          </Typography>

          <Typography color="text.secondary">
            No pending waiter requests.
          </Typography>
        </Paper>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: {
              xs: "1fr",
              lg: "repeat(2, minmax(0, 1fr))",
            },
            gap: 2,
          }}
        >
          {requests.map((request) => (
            <Paper
              key={request.request_id}
              variant="outlined"
              sx={{ p: 3, borderRadius: 3 }}
            >
              {/* Request header */}
              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 2,
                }}
              >
                <NotificationsNoneIcon
                  color="primary"
                  sx={{ fontSize: 32 }}
                />

                <Box sx={{ flexGrow: 1 }}>
                  <Typography
                    variant="h6"
                    fontWeight={600}
                  >
                    Table{" "}
                    {String(request.table_number).padStart(
                      2,
                      "0"
                    )}
                  </Typography>

                  <Typography
                    variant="caption"
                    color="text.secondary"
                  >
                    Request #{request.request_id}
                  </Typography>
                </Box>

                <Chip
                  label="Pending"
                  color="warning"
                  size="small"
                />
              </Box>

              <Typography
                color="text.secondary"
                sx={{ mt: 2 }}
              >
                Customer is requesting waiter assistance.
              </Typography>

              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ display: "block", mt: 1 }}
              >
                Requested at:{" "}
                {new Date(
                  request.created_at * 1000
                ).toLocaleString()}
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Button
                variant="contained"
                startIcon={<CheckCircleOutlineIcon />}
                fullWidth
                disabled={completingId !== null}
                onClick={() =>
                  completeRequest(request.request_id)
                }
              >
                {completingId === request.request_id
                  ? "Completing..."
                  : "Mark completed"}
              </Button>
            </Paper>
          ))}
        </Box>
      )}
    </Box>
  );
}

export default AdminRequestsPage;
