import {
  Card,
  CardMedia,
  CardContent,
  Typography,
  Box,
  IconButton,
  Chip,
} from "@mui/material";

import AddIcon from "@mui/icons-material/Add";
import LocalFireDepartmentOutlinedIcon from
  "@mui/icons-material/LocalFireDepartmentOutlined";

function FoodCard({ item, onSelect, compact = false }) {
    if (compact) {
  return (
    <Card
      sx={{
        width: 136,
        flexShrink: 0,
        p: 1,
        borderRadius: "16px",
        border: "1px solid #F2EAE2",
        boxShadow: "0 2px 8px rgba(0,0,0,0.04)",
      }}
    >
      <Box
        component="img"
        src={item.image || "/food-placeholder.svg"}
        alt={item.name}
        loading="lazy"
        onError={(event) => {
          if (!event.currentTarget.src.endsWith(
            "/food-placeholder.svg"
          )) {
            event.currentTarget.src =
              "/food-placeholder.svg";
          }
        }}
        sx={{
          width: "100%",
          height: 90,
          objectFit: "cover",
          borderRadius: "12px",
          display: "block",
          cursor: "pointer",
        }}
        onClick={() => onSelect(item)}
      />

      <Typography
        sx={{
          fontSize: "0.8rem",
          fontWeight: 600,
          lineHeight: 1.4,
          mt: 1,
          height: 36,
          textAlign: "left",
          overflow: "hidden",
          display: "-webkit-box",
          WebkitLineClamp: 2,
          WebkitBoxOrient: "vertical",
        }}
      >
        {item.name}
      </Typography>

      <Typography
        color="text.secondary"
        sx={{
          fontSize: "0.7rem",
          textAlign: "left",
          mt: 0.5,
        }}
      >
        {item.calories != null
          ? `${item.calories} kcal`
          : "Calories unavailable"}
      </Typography>

      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          mt: 1,
        }}
      >
        <Typography
          sx={{
            color: "#C95000",
            fontWeight: 700,
            fontSize: "0.85rem",
          }}
        >
          ${item.price.toFixed(2)}
        </Typography>

        <IconButton
          size="small"
          aria-label={`Add ${item.name}`}
          onClick={() => onSelect(item)}
          sx={{
            bgcolor: "primary.main",
            color: "primary.contrastText",
            width: 28,
            height: 28,

            "&:hover": {
              bgcolor: "primary.light",
            },
          }}
        >
          <AddIcon sx={{ fontSize: 18 }} />
        </IconButton>
      </Box>
    </Card>
  );
}
  return (
    <Card
      sx={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        borderRadius: "22px",
        overflow: "hidden",
        border: "1px solid #F2EAE2",
        boxShadow: "0 4px 18px rgba(50, 30, 10, 0.04)",
        transition: "transform 0.25s, box-shadow 0.25s",

        "@media (hover: hover)": {
          "&:hover": {
            transform: "translateY(-4px)",
            boxShadow: "0 10px 24px rgba(50, 30, 10, 0.10)",
          },

          "&:hover img": {
            transform: "scale(1.05)",
          },
        },
      }}
    >
      <Box
        sx={{
          position: "relative",
          overflow: "hidden",
          m: 1,
          borderRadius: "16px",
        }}
      >
        <CardMedia
          component="img"
          image={item.image || "/food-placeholder.svg"}
          alt={item.name}
          loading="lazy"
          onError={(event) => {
            if (!event.currentTarget.src.endsWith(
              "/food-placeholder.svg"
            )) {
              event.currentTarget.src = "/food-placeholder.svg";
            }
          }}
          sx={{
            height: { xs: 140, sm: 190 },
            objectFit: "cover",
            transition: "transform 0.4s ease",
          }}
        />

        {item.popular && (
          <Chip
            label="Popular"
            size="small"
            sx={{
              position: "absolute",
              top: 8,
              left: 8,
              bgcolor: "rgba(255,255,255,0.95)",
              color: "#C95000",
              fontSize: "0.68rem",
              fontWeight: 700,
              backdropFilter: "blur(8px)",
            }}
          />
        )}
      </Box>

      <CardContent
        sx={{
          flexGrow: 1,
          display: "flex",
          flexDirection: "column",
          px: { xs: 1.5, sm: 2 },
          pt: 1,
          pb: "14px !important",
        }}
      >
        <Typography
          fontWeight={650}
          sx={{
            fontSize: { xs: "0.9rem", sm: "1rem" },
            lineHeight: 1.4,
            mb: 0.8,
          }}
        >
          {item.name}
        </Typography>

        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 0.5,
          }}
        >
          <LocalFireDepartmentOutlinedIcon
            sx={{ fontSize: 16, color: "#E99A63" }}
          />

          <Typography
            variant="caption"
            color="text.secondary"
          >
            {item.calories != null
              ? `${item.calories} kcal`
              : "Calories unavailable"}
          </Typography>
        </Box>

        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            mt: "auto",
            pt: 1.5,
          }}
        >
          <Typography
            fontWeight={750}
            sx={{
              color: "#C95000",
              fontSize: "1.15rem",
            }}
          >
            ${item.price.toFixed(2)}
          </Typography>

          <IconButton
            aria-label={`Select ${item.name}`}
            onClick={() => onSelect(item)}
            sx={{
              width: 38,
              height: 38,
              bgcolor: "primary.main",
              color: "primary.contrastText",
              transition: "transform 0.2s",

              "&:hover": {
                bgcolor: "primary.light",
                transform: "scale(1.08)",
              },
            }}
          >
            <AddIcon fontSize="small" />
          </IconButton>
        </Box>
      </CardContent>
    </Card>
  );
}

export default FoodCard;