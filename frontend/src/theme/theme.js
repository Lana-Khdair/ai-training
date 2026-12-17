import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    primary: {
      main: "#FF781F",
      contrastText: "#202020",
    },
    secondary: {
      main: "#FFE4CC",
    },
    background: {
      default: "#FFF9F3",
      paper: "#FFFFFF",
    },
    text: {
      primary: "#202020",
      secondary: "#666666",
    },
  },

  typography: {
    fontFamily: '"Poppins", Arial, sans-serif',
    h4: {
      fontWeight: 700,
    },
    h5: {
      fontWeight: 600,
    },
    button: {
      textTransform: "none",
      fontWeight: 600,
    },
  },

  shape: {
    borderRadius: 16,
  },

  components: {
    MuiButton: {
      defaultProps: {
        disableElevation: true,
      },
      styleOverrides: {
        root: {
          borderRadius: 12,
          padding: "10px 20px",
        },
      },
    },

   MuiCard: {
  styleOverrides: {
    root: {
      borderRadius: 22,
      boxShadow: "0 4px 18px rgba(50,30,10,0.04)",
    },
  },
},

MuiOutlinedInput: {
  styleOverrides: {
    root: {
      borderRadius: 18,
      backgroundColor: "#FFFFFF",

      "& .MuiOutlinedInput-notchedOutline": {
        borderColor: "#EDE5DD",
      },
    },
  },
},

MuiChip: {
  styleOverrides: {
    root: {
      borderRadius: 24,
      fontWeight: 500,
    },
  },
},

MuiDialog: {
  styleOverrides: {
    paper: {
      borderRadius: 24,
    },
  },
},

MuiBottomNavigation: {
  styleOverrides: {
    root: {
      height: 68,
    },
  },
},

MuiFab: {
  styleOverrides: {
    root: {
      boxShadow: "0 6px 20px rgba(255,120,31,0.30)",
    },
  },
},
  },
});

export default theme;