import { useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Typography,
  Box,
  Button,
  IconButton,
  Divider,
  Radio,
  Checkbox,
  FormControlLabel,
  TextField,
  Alert,
} from "@mui/material";

import AddIcon from "@mui/icons-material/Add";
import RemoveIcon from "@mui/icons-material/Remove";
import CloseIcon from "@mui/icons-material/Close";

import { useCart } from "../context/CartContext";

function FoodDetailsDialog({
  item,
  onClose,
  source = "manual",
}) {
  const { addToCart } = useCart();

  const groups = item.modifier_groups || [];

  const [quantity, setQuantity] = useState(1);
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");

  // Initialize selections using the menu's default options
  const [selections, setSelections] = useState(() =>
    Object.fromEntries(
      groups.map((group) => [
        group.id,
        group.options
          .filter((option) => option.default)
          .map((option) => option.id),
      ])
    )
  );

  const handleSelection = (group, optionId) => {
    setError("");

    setSelections((previous) => {
      const current = previous[group.id] || [];
      const max = group.maxSelections ?? group.options.length;

      // Single selection, such as pizza size
      if (max === 1) {
        return {
          ...previous,
          [group.id]:
            current.includes(optionId) && !group.required &&
            !(group.minSelections > 0)
              ? []
              : [optionId],
        };
      }

      // Multiple selections, such as extras
      if (current.includes(optionId)) {
        return {
          ...previous,
          [group.id]: current.filter(
            (id) => id !== optionId
          ),
        };
      }

      if (current.length >= max) {
        return previous;
      }

      return {
        ...previous,
        [group.id]: [...current, optionId],
      };
    });
  };

  // Calculate the additional price of selected modifiers
  const extrasCents = groups.reduce((total, group) => {
    const selected = selections[group.id] || [];

    return total + group.options
      .filter((option) => selected.includes(option.id))
      .reduce(
        (sum, option) =>
          sum + Math.round((option.priceDelta || 0) * 100),
        0
      );
  }, 0);

  const unitPriceCents =
    Math.round(item.price * 100) + extrasCents;

  const totalPrice = (unitPriceCents * quantity) / 100;

  const handleAddToCart = () => {
    // Validate required modifier groups
    for (const group of groups) {
      const selected = selections[group.id] || [];

      const min = group.minSelections ??
        (group.required ? 1 : 0);

      const max = group.maxSelections ??
        group.options.length;

      if (selected.length < min || selected.length > max) {
        setError(`Please check your selections for ${group.name}.`);
        return;
      }
    }

    if (item.price_imputed) {
      setError("This item's price is not confirmed.");
      return;
    }

    // Store selected option names for displaying in the cart
    const modifierNames = groups.flatMap((group) =>
      group.options
        .filter((option) =>
          (selections[group.id] || []).includes(option.id)
        )
        .map((option) => option.name)
    );

    addToCart({
      menu_item_id: item.id,
      name: item.name,
      image: item.image,
      quantity,
      modifiers: selections,
      modifierNames,
      notes: notes.trim(),
      unitPriceCents,
      source,
    });

    onClose();
  };

  return (
    <Dialog
      open
      onClose={onClose}
      fullWidth
      maxWidth="xs"
    >
      <DialogTitle
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          fontWeight: 700,
        }}
      >
        {item.name}

        <IconButton
          onClick={onClose}
          aria-label="Close food details"
        >
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent>
        <Box
          component="img"
          src={item.image || "/food-placeholder.svg"}
          alt={item.name}
          onError={(event) => {
            if (!event.currentTarget.src.endsWith(
              "/food-placeholder.svg"
            )) {
              event.currentTarget.src = "/food-placeholder.svg";
            }
          }}
          sx={{
            width: "100%",
            height: 210,
            objectFit: "cover",
            borderRadius: "18px",
            mb: 2,
          }}
        />

        <Box
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            mb: 2,
          }}
        >
          <Typography
            variant="h5"
            fontWeight={700}
            color="primary.dark"
          >
            ${item.price.toFixed(2)}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
          >
            {item.calories != null
              ? `${item.calories} kcal`
              : "Calories unavailable"}
          </Typography>
        </Box>

        <Typography color="text.secondary" sx={{ mb: 2 }}>
          {item.description}
        </Typography>

        <Typography fontWeight={600}>
          Ingredients
        </Typography>

        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 1 }}
        >
          {item.ingredients?.join(", ") || "Not available"}
        </Typography>

        <Typography
          variant="caption"
          color="text.secondary"
        >
          For food allergies, please confirm ingredients
          with restaurant staff.
        </Typography>

        {/* Dynamic modifier groups */}
        {groups.map((group) => {
          const selected = selections[group.id] || [];

          const min = group.minSelections ??
            (group.required ? 1 : 0);

          const max = group.maxSelections ??
            group.options.length;

          return (
            <Box key={group.id} sx={{ mt: 3 }}>
              <Divider sx={{ mb: 2 }} />

              <Box
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <Typography fontWeight={600}>
                  {group.name}
                </Typography>

                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  {min > 0 ? "Required" : "Optional"}
                </Typography>
              </Box>

              <Typography
                variant="caption"
                color="text.secondary"
              >
                {min === max
                  ? `Select ${max}`
                  : `Select ${min}–${max}`}
              </Typography>

              {group.options.map((option) => {
                const checked = selected.includes(option.id);

                const disabled =
                  max > 1 &&
                  !checked &&
                  selected.length >= max;

                const Control =
                  max === 1 && min > 0 ? Radio : Checkbox;

                return (
                  <Box
                    key={option.id}
                    sx={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 1,
                    }}
                  >
                    <FormControlLabel
                      label={option.name}
                      control={
                        <Control
                          checked={checked}
                          disabled={disabled}
                          onChange={() =>
                            handleSelection(group, option.id)
                          }
                        />
                      }
                    />

                    <Typography
                      variant="body2"
                      color="text.secondary"
                      sx={{ flexShrink: 0 }}
                    >
                      {option.priceDelta
                        ? `${option.priceDelta > 0 ? "+" : "-"}$${Math.abs(option.priceDelta).toFixed(2)}`
                        : "Included"}
                    </Typography>
                  </Box>
                );
              })}
            </Box>
          );
        })}

        <Divider sx={{ my: 3 }} />

        <TextField
          fullWidth
          multiline
          rows={2}
          label="Special instructions"
          placeholder="Any special requests?"
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          slotProps={{
            htmlInput: { maxLength: 500 },
          }}
        />

        {/* Quantity controls */}
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 3,
            mt: 3,
          }}
        >
          <IconButton
            aria-label="Decrease quantity"
            disabled={quantity <= 1}
            onClick={() => setQuantity(quantity - 1)}
            sx={{ bgcolor: "secondary.main" }}
          >
            <RemoveIcon />
          </IconButton>

          <Typography variant="h6" fontWeight={700}>
            {quantity}
          </Typography>

          <IconButton
            aria-label="Increase quantity"
            disabled={quantity >= 50}
            onClick={() => setQuantity(quantity + 1)}
            sx={{ bgcolor: "secondary.main" }}
          >
            <AddIcon />
          </IconButton>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {error}
          </Alert>
        )}
      </DialogContent>

      <DialogActions sx={{ p: 3, pt: 1 }}>
        <Button
          fullWidth
          variant="contained"
          onClick={handleAddToCart}
          sx={{
            py: 1.5,
            borderRadius: "16px",
            fontSize: "1rem",
          }}
        >
          Add to cart · ${totalPrice.toFixed(2)}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default FoodDetailsDialog;