// Tailwind CSS configuration matching the Stitch DESIGN.md & code.html tokens
window.tailwind = window.tailwind || {};
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#0D9488",
          hover: "#0F766E",
          light: "#F0FDFA",
          border: "#99F6E4",
          dark: "#14B8A6"
        },
        secondary: {
          DEFAULT: "#0284C7",
          hover: "#0369A1",
          light: "#F0F9FF",
          border: "#BAE6FD"
        },
        tertiary: {
          DEFAULT: "#10B981",
          hover: "#059669",
          light: "#ECFDF5",
          border: "#A7F3D0"
        },
        warning: {
          DEFAULT: "#F59E0B",
          hover: "#D97706",
          light: "#FFFBEB",
          border: "#FDE68A"
        },
        error: {
          DEFAULT: "#EF4444",
          hover: "#DC2626",
          light: "#FEF2F2",
          border: "#FECACA"
        },
        canvas: {
          light: "#F8FAFC",
          dark: "#080D1A"
        },
        card: {
          light: "#FFFFFF",
          dark: "#0F172A"
        },
        border: {
          light: "#E2E8F0",
          dark: "#1E293B"
        },
        shell: {
          navy: "#0B132B",
          slate: "#1C2541",
          active: "#1E293B"
        }
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"]
      },
      boxShadow: {
        scada: "0 1px 3px 0 rgba(15, 23, 42, 0.05), 0 1px 2px -1px rgba(15, 23, 42, 0.05)",
        "scada-hover": "0 4px 6px -1px rgba(15, 23, 42, 0.07), 0 2px 4px -2px rgba(15, 23, 42, 0.05)",
        "scada-elevated": "0 20px 25px -5px rgba(15, 23, 42, 0.1), 0 8px 10px -6px rgba(15, 23, 42, 0.08)"
      }
    }
  }
};
