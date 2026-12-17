import { useEffect, useState } from "react";
import FoodDetailsDialog from "../../components/FoodDetailsDialog";
import {
  Box,
  Typography,
  TextField,
  InputAdornment,
  Chip,
  CircularProgress,
  Alert,
} from "@mui/material";

import SearchIcon from "@mui/icons-material/Search";

import FoodCard from "../../components/FoodCard";
import api from "../../services/api";

function MenuPage() {
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [recommendations, setRecommendations] = useState({
  personalized: false,
  items: [],
});
  const [category, setCategory] = useState("All");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedItem, setSelectedItem] = useState(null);

  useEffect(() => {
  Promise.all([
    api.get("/menu"),
    api.get("/menu/categories"),
  ])
    .then(([menuResponse, categoriesResponse]) => {
      setItems(menuResponse.data);
      setCategories(categoriesResponse.data);
    })
    .catch(() => {
      setError("Unable to load the menu. Please try again.");
    })
    .finally(() => {
      setLoading(false);
    });

  api.get("/menu/recommendations")
    .then((response) => {
      setRecommendations(response.data);
    })
    .catch((err) => {
      console.error(
        "Unable to load recommendations",
        err
      );
    });
}, []);
  const filteredItems = items.filter((item) => {
    const matchesCategory =
      category === "All" ||
      item.primary_category === category;

    const query = search.trim().toLowerCase();

    const matchesSearch =
      item.name.toLowerCase().includes(query) ||
      (item.description || "").toLowerCase().includes(query) ||
      (item.ingredients || []).some((ingredient) =>
        ingredient.toLowerCase().includes(query)
      );

    return matchesCategory && matchesSearch;
  });

  const showRecommendations =
  category === "All" &&
  !search.trim() &&
  recommendations.items.length > 0;

  const renderFoodGrid = (foodItems) => (
    <Box
      sx={{
        display: "grid",
        gridTemplateColumns: {
          xs: "repeat(2, minmax(0, 1fr))",
          sm: "repeat(3, minmax(0, 1fr))",
          md: "repeat(4, minmax(0, 1fr))",
        },
        gap: { xs: 1.5, sm: 2 },
      }}
    >
      {foodItems.map((item) => (
        <FoodCard
          key={item.id}
          item={item}
          onSelect={setSelectedItem}
        />
      ))}
    </Box>
  );

  return (
    <Box>
      <Typography
        variant="h4"
        sx={{
          fontSize: { xs: "1.7rem", sm: "2.2rem" },
          mb: 1,
        }}
      >
        What are you craving today?
      </Typography>

      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Discover your next favorite meal.
      </Typography>

      <TextField
        fullWidth
        placeholder="Search for your favorite food..."
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        slotProps={{
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon />
              </InputAdornment>
            ),
          },
        }}
        sx={{
          bgcolor: "background.paper",
          borderRadius: 2,
          mb: 3,
        }}
      />

      <Box
        sx={{
          display: "flex",
          gap: 1,
          overflowX: "auto",
          pb: 2,
          mb: 2,
        }}
      >
        {["All", ...categories.map((item) => item.name)].map(
          (name) => (
            <Chip
              key={name}
              label={name}
              clickable
              onClick={() => setCategory(name)}
              color={category === name ? "primary" : "default"}
              sx={{
  px: 1.5,
  height: 42,
  flexShrink: 0,
  fontWeight: category === name ? 600 : 500,
  borderRadius: "24px",
  transition: "all 0.2s ease",

  ...(category === name
    ? {
        bgcolor: "primary.main",
        color: "primary.contrastText",
        boxShadow: "0 4px 12px rgba(255,120,31,0.2)",
      }
    : {
        bgcolor: "#FFFFFF",
        border: "1px solid #F0E7DF",
        color: "text.secondary",
      }),
}}
            />
          )
        )}
      </Box>

      {loading && (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CircularProgress />
        </Box>
      )}

      {error && (
        <Alert severity="error">
          {error}
        </Alert>
      )}

      {!loading && !error && (
        <>
          {showRecommendations && (
  <Box sx={{ mb: 4 }}>
    <Typography variant="h5" sx={{ mb: 0.5 }}>
      {recommendations.personalized
        ? "Recommended for you"
        : "Popular dishes"}
    </Typography>

    <Typography
      variant="body2"
      color="text.secondary"
      sx={{ mb: 2 }}
    >
      {recommendations.personalized
        ? "Selected based on your tastes and previous orders."
        : "Discover some of our customer favorites."}
    </Typography>

    {renderFoodGrid(recommendations.items)}
  </Box>
)}

          <Typography variant="h5" sx={{ mb: 2 }}>
            {category === "All"
              ? "Explore our menu"
              : category}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ mb: 2 }}
          >
            {filteredItems.length} items
          </Typography>

          {filteredItems.length > 0 ? (
            renderFoodGrid(filteredItems)
          ) : (
            <Alert severity="info">
              No matching food items found.
            </Alert>
          )}
        </>
      )}

      {selectedItem && (
  <FoodDetailsDialog
    key={selectedItem.id}
    item={selectedItem}
    onClose={() => setSelectedItem(null)}
    source="manual"
  />
)}
    </Box>
  );
}

export default MenuPage;