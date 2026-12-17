import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Box,
  Typography,
  Button,
  TextField,
  Card,
  Alert,
  CircularProgress,
  InputAdornment,
} from "@mui/material";

import RestaurantMenuIcon from "@mui/icons-material/RestaurantMenu";
import TableRestaurantIcon from "@mui/icons-material/TableRestaurant";
import PhoneIcon from "@mui/icons-material/Phone";

import api from "../../services/api";

function WelcomePage() {
  const { qrToken } = useParams();
  const navigate = useNavigate();

  const [table, setTable] = useState(null);
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get(`/tables/${qrToken}`)
      .then((response) => {
        setTable(response.data);
      })
      .catch(() => {
        setError("Invalid QR code. Please scan your table's QR code.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, [qrToken]);

  const handleLogin = async (event) => {
    event.preventDefault();

    setError("");
    setSubmitting(true);

    try {
      const response = await api.post("/visits", {
        phone_number: phone,
        qr_token: qrToken,
      });

      const data = response.data;

      sessionStorage.setItem(
        "customer_token",
        data.access_token
      );

      sessionStorage.setItem(
        "customer",
        JSON.stringify({
          customer_id: data.customer_id,
          visit_id: data.visit_id,
          table_number: data.table_number,
        })
      );

      navigate("/menu", { replace: true });

    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to continue. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: "100dvh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        p: 3,
      }}
    >
      <Card
        sx={{
          width: "100%",
          maxWidth: 420,
          p: 4,
          textAlign: "center",
        }}
      >
        <RestaurantMenuIcon
          color="primary"
          sx={{ fontSize: 64, mb: 2 }}
        />

        <Typography variant="h4" gutterBottom>
          Welcome to AI Waiter
        </Typography>

        <Typography color="text.secondary" sx={{ mb: 3 }}>
          Your favorite food, just a tap away.
        </Typography>

        {loading && <CircularProgress />}

        {table && (
          <Box
            sx={{
              bgcolor: "secondary.main",
              borderRadius: 3,
              p: 2,
              mb: 3,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: 1,
            }}
          >
            <TableRestaurantIcon />

            <Typography fontWeight={600}>
              Table {table.table_number}
            </Typography>
          </Box>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {table && (
          <Box component="form" onSubmit={handleLogin}>
            <TextField
              fullWidth
              required
              type="tel"
              label="Phone number"
              placeholder="059 XXX XXXX"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              slotProps={{
                input: {
                  startAdornment: (
                    <InputAdornment position="start">
                      <PhoneIcon />
                    </InputAdornment>
                  ),
                },
              }}
              sx={{ mb: 2 }}
            />

            <Button
              fullWidth
              type="submit"
              variant="contained"
              size="large"
              disabled={submitting || !phone.trim()}
            >
              {submitting ? "Please wait..." : "Continue"}
            </Button>

            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ mt: 2 }}
            >
              Enjoy a personalized dining experience.
            </Typography>
          </Box>
        )}
      </Card>
    </Box>
  );
}

export default WelcomePage;