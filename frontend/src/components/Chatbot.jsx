import { useState, useEffect, useRef } from "react";

import {
  Box,
  Typography,
  IconButton,
  TextField,
  Chip,
  Avatar,
  Paper,
  CircularProgress,
  Alert,
} from "@mui/material";

import SmartToyOutlinedIcon from
  "@mui/icons-material/SmartToyOutlined";
import CloseIcon from "@mui/icons-material/Close";
import SendIcon from "@mui/icons-material/Send";

import FoodCard from "./FoodCard";
import FoodDetailsDialog from "./FoodDetailsDialog";
import api from "../services/api";

const suggestions = [
  "What are your most popular dishes?",
  "Recommend something under $15",
  "What are your healthy options?",
  "شو بتنصحني أطلب؟",
];

const welcomeMessage = {
  role: "assistant",
  content:
    "Hi there! 👋 I'm your AI waiter. What are you craving today?",
  items: [],
};

function Chatbot({ open, onClose }) {
  const [messages, setMessages] = useState([
    welcomeMessage,
  ]);

  const [sessionId, setSessionId] = useState(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedItem, setSelectedItem] = useState(null);

  const messagesEndRef = useRef(null);
  const sendingRef = useRef(false);

  // Scroll to the latest message
  useEffect(() => {
    if (open) {
      messagesEndRef.current?.scrollIntoView({
        behavior: "smooth",
      });
    }
  }, [messages, loading, open]);

  const sendMessage = async (text) => {
    const message = text.trim();

    if (
      !message ||
      message.length > 2000 ||
      sendingRef.current
    ) return;

    sendingRef.current = true;

    setInput("");
    setError("");
    setLoading(true);

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: message,
        items: [],
      },
    ]);

    try {
      const response = await api.post("/chat", {
        message,
        session_id: sessionId,
      });

      const data = response.data;

      // Keep the same conversation session
      setSessionId(data.session_id);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer,
          items: data.recommended_items || [],
        },
      ]);
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : "Something went wrong. Please try again."
      );

      setInput(message);
    } finally {
      setLoading(false);
      sendingRef.current = false;
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    sendMessage(input);
  };

  if (!open) return null;

  return (
    <>
      <Paper
        role="dialog"
        aria-label="AI Waiter chatbot"
        elevation={12}
        sx={{
  position: "fixed",
  bottom: 85,
  right: { xs: 12, sm: 24 },

  width: {
    xs: "calc(100% - 24px)",
    sm: 400,
  },

  maxWidth: 400,
  height: "min(580px, calc(100dvh - 180px))",

  borderRadius: "24px",
  overflow: "hidden",
  zIndex: 1250,

  display: "flex",
  flexDirection: "column",
  bgcolor: "background.default",
}}
      >
        {/* Chat header */}
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1.5,
            p: 2,
            bgcolor: "primary.main",
            color: "primary.contrastText",
          }}
        >
          <Avatar
            sx={{
              bgcolor: "#FFFFFF",
              color: "#C95000",
              width: 44,
              height: 44,
            }}
          >
            <SmartToyOutlinedIcon />
          </Avatar>

          <Box sx={{ flex: 1, textAlign: "left" }}>
  <Typography fontWeight={700}>
    AI Waiter
  </Typography>

  <Typography variant="caption">
    Your personal dining assistant
  </Typography>
</Box>

          <IconButton
            onClick={onClose}
            aria-label="Close chatbot"
            sx={{ color: "inherit" }}
          >
            <CloseIcon />
          </IconButton>
        </Box>

        {/* Conversation messages */}
        <Box
          sx={{
            flex: 1,
            minHeight: 0,
            overflowY: "auto",
            p: 1.5,
            display: "flex",
            flexDirection: "column",
            gap: 1.5,
          }}
        >
          {messages.map((message, index) => {
            const isUser = message.role === "user";

            return (
              <Box
                key={index}
                sx={{
                  display: "flex",
                  alignItems: "flex-start",
                  justifyContent: isUser
                    ? "flex-end"
                    : "flex-start",
                  gap: 1,
                }}
              >
                {!isUser && (
                  <Avatar
                    sx={{
                      width: 30,
                      height: 30,
                      bgcolor: "secondary.main",
                      color: "#C95000",
                    }}
                  >
                    <SmartToyOutlinedIcon
                      sx={{ fontSize: 18 }}
                    />
                  </Avatar>
                )}

                <Box
                  sx={{
                    maxWidth: isUser ? "85%" : "calc(100% - 38px)",
minWidth: 0,
flex: isUser ? "0 1 auto" : 1,
                  }}
                >
                  {/* Message bubble */}
                  <Box
                    dir="auto"
                    sx={{
                      bgcolor: isUser
                        ? "primary.main"
                        : "background.paper",

                      color: "text.primary",

                      borderRadius: isUser
                        ? "18px 18px 4px 18px"
                        : "4px 18px 18px 18px",

                      p: 1.5,

                      boxShadow:
                        "0 2px 8px rgba(0,0,0,0.03)",
                    }}
                  >
                    <Typography
                      variant="body2"
                      sx={{
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                        lineHeight: 1.8,
                          textAlign: "start",
                      }}
                    >
                      {message.content}
                    </Typography>
                  </Box>

                  {/* Recommended food cards */}
{!isUser && message.items?.length > 0 && (
  <Box sx={{ mt: 1.5, minWidth: 0 }}>
    <Box
      sx={{
        display: "flex",
        gap: 1,
        overflowX: "auto",
        pb: 1,
        scrollSnapType: "x mandatory",

        "&::-webkit-scrollbar": {
          height: 4,
        },

        "&::-webkit-scrollbar-thumb": {
          bgcolor: "#E2C5AC",
          borderRadius: 10,
        },
      }}
    >
      {message.items.map((item) => (
        <Box
          key={item.id}
          sx={{
            flexShrink: 0,
            scrollSnapAlign: "start",
          }}
        >
          <FoodCard
            item={item}
            onSelect={setSelectedItem}
            compact
          />
        </Box>
      ))}
    </Box>

    {message.items.length > 2 && (
      <Typography
        variant="caption"
        color="text.secondary"
        sx={{
          display: "block",
          textAlign: "left",
          fontSize: "0.65rem",
          mt: 0.5,
        }}
      >
        Scroll to explore more dishes
      </Typography>
    )}
  </Box>
)}
  </Box>
              </Box>
            );
          })}
          {/* Suggested questions */}
          {messages.length === 1 && !loading && (
            <Box sx={{ ml: 4.5 }}>
              <Typography
                variant="caption"
                color="text.secondary"
              >
                Try asking me
              </Typography>

              <Box
                sx={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "flex-start",
                  gap: 1,
                  mt: 1,
                }}
              >
                {suggestions.map((suggestion) => (
                  <Chip
                    key={suggestion}
                    label={suggestion}
                    clickable
                    variant="outlined"
                    onClick={() =>
                      sendMessage(suggestion)
                    }
                    sx={{
                      bgcolor: "#FFFFFF",
                      borderColor: "#F0D8C4",
                      maxWidth: "100%",
                      height: "auto",

                      "& .MuiChip-label": {
                        whiteSpace: "normal",
                        py: 1,
                      },
                    }}
                  />
                ))}
              </Box>
            </Box>
          )}

          {/* Loading indicator */}
          {loading && (
            <Box
              sx={{
                display: "flex",
                alignItems: "center",
                gap: 1,
              }}
            >
              <Avatar
                sx={{
                  width: 30,
                  height: 30,
                  bgcolor: "secondary.main",
                  color: "#C95000",
                }}
              >
                <SmartToyOutlinedIcon
                  sx={{ fontSize: 18 }}
                />
              </Avatar>

              <Box
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 1,
                  bgcolor: "#FFFFFF",
                  borderRadius: "18px",
                  p: 1.5,
                }}
              >
                <CircularProgress size={16} />

                <Typography
                  variant="caption"
                  color="text.secondary"
                >
                  Finding the best options...
                </Typography>
              </Box>
            </Box>
          )}

          {error && (
            <Alert severity="error">
              {error}
            </Alert>
          )}

          <div ref={messagesEndRef} />
        </Box>

        {/* Message input */}
        <Box
          component="form"
          onSubmit={handleSubmit}
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1,
            p: 1.5,
            bgcolor: "background.paper",
            borderTop: "1px solid #F2EAE2",
          }}
        >
          <TextField
            fullWidth
            size="small"
            placeholder="Ask me about the menu..."
            value={input}
            disabled={loading}
            onChange={(event) =>
              setInput(event.target.value)
            }
            slotProps={{
              htmlInput: {
                maxLength: 2000,
                dir: "auto",
                "aria-label": "Chat message",
              },
            }}
            sx={{
              "& .MuiOutlinedInput-root": {
                borderRadius: "24px",
              },
            }}
          />

          <IconButton
            type="submit"
            aria-label="Send message"
            disabled={!input.trim() || loading}
            sx={{
              bgcolor: "primary.main",
              color: "primary.contrastText",
              width: 42,
              height: 42,

              "&:hover": {
                bgcolor: "primary.light",
              },
            }}
          >
            <SendIcon fontSize="small" />
          </IconButton>
        </Box>
      </Paper>

      {/* Reuse existing customization dialog */}
      {selectedItem && (
        <FoodDetailsDialog
          key={selectedItem.id}
          item={selectedItem}
          onClose={() => setSelectedItem(null)}
          source="chatbot"
        />
      )}
    </>
  );
}

export default Chatbot;