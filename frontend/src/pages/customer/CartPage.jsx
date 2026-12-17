import { useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Box,
  Typography,
  Card,
  Button,
  IconButton,
  Divider,
  Alert,
  CircularProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
} from "@mui/material";

import AddIcon from "@mui/icons-material/Add";
import RemoveIcon from "@mui/icons-material/Remove";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutlined";
import ShoppingBagOutlinedIcon from "@mui/icons-material/ShoppingBagOutlined";
import ArrowBackIcon from "@mui/icons-material/ArrowBack";

import { useCart } from "../../context/CartContext";
import api from "../../services/api";

function CartPage() {
  const navigate = useNavigate();

  const {
    cartItems,
    cartCount,
    totalPrice,
    removeFromCart,
    updateQuantity,
    clearCart,
  } = useCart();

  const [submitting, setSubmitting] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [error, setError] = useState("");

  const customer = JSON.parse(
    sessionStorage.getItem("customer") || "null"
  );

  const handlePlaceOrder = async () => {
    if (!cartItems.length || submitting) return;

    setSubmitting(true);
    setConfirmOpen(false);
    setError("");

    // Determine whether the order came from the menu,
    // chatbot, or both.
    const sources = new Set(
      cartItems.map((item) => item.source || "manual")
    );

    const source =
      sources.size > 1
        ? "mixed"
        : [...sources][0];

    const payload = {
      source,
      items: cartItems.map((item) => ({
        menu_item_id: item.menu_item_id,
        quantity: item.quantity,
        modifiers: item.modifiers,
        notes: item.notes,
      })),
    };

    try {
      await api.post("/orders", payload);

      clearCart();

      navigate("/orders", {
        state: { orderPlaced: true },
        replace: true,
      });
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : "Unable to place your order. Check with staff before retrying."
      );
    } finally {
      setSubmitting(false);
    }
  };

  // Empty cart
  if (cartItems.length === 0) {
    return (
      <Box
        sx={{
          textAlign: "center",
          py: 8,
        }}
      >
        <Box
          sx={{
            width: 100,
            height: 100,
            borderRadius: "50%",
            bgcolor: "secondary.main",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            mx: "auto",
            mb: 3,
          }}
        >
          <ShoppingBagOutlinedIcon
            sx={{
              fontSize: 48,
              color: "primary.dark",
            }}
          />
        </Box>

        <Typography variant="h5" sx={{ mb: 1 }}>
          Your cart is empty
        </Typography>

        <Typography
          color="text.secondary"
          sx={{ mb: 3 }}
        >
          Discover something delicious from our menu.
        </Typography>

        <Button
          variant="contained"
          onClick={() => navigate("/menu")}
        >
          Explore menu
        </Button>
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" sx={{ mb: 1 }}>
        Your Cart
      </Typography>

      <Typography
        color="text.secondary"
        sx={{ mb: 3 }}
      >
        Review your order before sending it to the kitchen.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: {
            xs: "1fr",
            md: "minmax(0, 2fr) minmax(0, 1fr)",
          },
          gap: 3,
          alignItems: "start",
        }}
      >
        {/* Cart items */}
        <Box sx={{ display: "grid", gap: 2 }}>
          {cartItems.map((item) => (
            <Card
              key={item.cartId}
              sx={{
                p: { xs: 1.5, sm: 2 },
                display: "flex",
                gap: 2,
                border: "1px solid #F2EAE2",
              }}
            >
              <Box
                component="img"
                src={item.image || "/food-placeholder.svg"}
                alt={item.name}
                onError={(event) => {
                  if (!event.currentTarget.src.endsWith(
                    "/food-placeholder.svg"
                  )) {
                    event.currentTarget.src =
                      "/food-placeholder.svg";
                  }
                }}
                sx={{
                  width: { xs: 85, sm: 120 },
                  height: { xs: 85, sm: 120 },
                  objectFit: "cover",
                  borderRadius: "16px",
                  flexShrink: 0,
                }}
              />

              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Box
                  sx={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    gap: 1,
                  }}
                >
                  <Typography fontWeight={600}>
                    {item.name}
                  </Typography>

                  <IconButton
                    size="small"
                    aria-label={`Remove ${item.name}`}
                    disabled={submitting}
                    onClick={() =>
                      removeFromCart(item.cartId)
                    }
                    sx={{ color: "text.secondary" }}
                  >
                    <DeleteOutlineIcon fontSize="small" />
                  </IconButton>
                </Box>

                {item.modifierNames?.length > 0 && (
                  <Typography
                    variant="body2"
                    color="text.secondary"
                    sx={{ mb: 0.5 }}
                  >
                    {item.modifierNames.join(", ")}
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

                <Box
                  sx={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: 1,
                    mt: 2,
                  }}
                >
                  <Typography
                    fontWeight={700}
                    sx={{
                      color: "#C95000",
                      fontSize: "1.1rem",
                    }}
                  >
                    ${(
                      item.unitPriceCents *
                      item.quantity / 100
                    ).toFixed(2)}
                  </Typography>

                  <Box
                    sx={{
                      display: "flex",
                      alignItems: "center",
                      gap: 1,
                      bgcolor: "#FFF3E8",
                      borderRadius: "24px",
                      px: 0.5,
                    }}
                  >
                    <IconButton
                      size="small"
                      aria-label="Decrease quantity"
                      disabled={
                        submitting || item.quantity <= 1
                      }
                      onClick={() =>
                        updateQuantity(
                          item.cartId,
                          item.quantity - 1
                        )
                      }
                    >
                      <RemoveIcon fontSize="small" />
                    </IconButton>

                    <Typography fontWeight={600}>
                      {item.quantity}
                    </Typography>

                    <IconButton
                      size="small"
                      aria-label="Increase quantity"
                      disabled={
                        submitting || item.quantity >= 50
                      }
                      onClick={() =>
                        updateQuantity(
                          item.cartId,
                          item.quantity + 1
                        )
                      }
                    >
                      <AddIcon fontSize="small" />
                    </IconButton>
                  </Box>
                </Box>
              </Box>
            </Card>
          ))}

          <Button
            startIcon={<ArrowBackIcon />}
            disabled={submitting}
            onClick={() => navigate("/menu")}
            sx={{ justifySelf: "start" }}
          >
            Continue exploring
          </Button>
        </Box>

        {/* Order summary */}
        <Card
          sx={{
            p: 3,
            border: "1px solid #F2EAE2",
            position: { md: "sticky" },
            top: 90,
          }}
        >
          <Typography variant="h5" sx={{ mb: 3 }}>
            Order summary
          </Typography>

          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              mb: 2,
            }}
          >
            <Typography color="text.secondary">
              Items
            </Typography>

            <Typography fontWeight={500}>
              {cartCount}
            </Typography>
          </Box>

          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              mb: 2,
            }}
          >
            <Typography color="text.secondary">
              Table
            </Typography>

            <Typography fontWeight={500}>
              {String(customer?.table_number).padStart(2, "0")}
            </Typography>
          </Box>

          <Divider sx={{ my: 2 }} />

          <Box
            sx={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              mb: 3,
            }}
          >
            <Typography fontWeight={600}>
              Total
            </Typography>

            <Typography
              variant="h5"
              fontWeight={700}
              sx={{ color: "#C95000" }}
            >
              ${totalPrice.toFixed(2)}
            </Typography>
          </Box>

          <Button
            fullWidth
            variant="contained"
            disabled={submitting || cartItems.length > 50}
            onClick={() => setConfirmOpen(true)}
            sx={{
              py: 1.5,
              borderRadius: "16px",
            }}
          >
            {submitting ? (
              <CircularProgress size={24} />
            ) : (
              "Place order"
            )}
          </Button>

          {cartItems.length > 50 && (
            <Alert severity="warning" sx={{ mt: 2 }}>
              Please reduce your cart to 50 entries or fewer.
            </Alert>
          )}

          <Typography
            variant="caption"
            color="text.secondary"
            sx={{
              display: "block",
              textAlign: "center",
              mt: 2,
            }}
          >
            Your order will be sent directly to the restaurant.
          </Typography>
        </Card>
      </Box>

      {/* Order confirmation */}
      <Dialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Confirm your order</DialogTitle>

        <DialogContent>
          <Typography>
            Send your order of {cartCount} item(s) to the
            restaurant for ${totalPrice.toFixed(2)}?
          </Typography>
        </DialogContent>

        <DialogActions sx={{ p: 2 }}>
          <Button
            onClick={() => setConfirmOpen(false)}
          >
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={handlePlaceOrder}
            disabled={submitting}
          >
            Confirm order
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default CartPage;