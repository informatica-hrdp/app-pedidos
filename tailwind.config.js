/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./cuentas/templates/**/*.html",
    "./catalogo/templates/**/*.html",
    "./comun/templates/**/*.html",
    "./pedidos/templates/**/*.html",
    "./reportes/templates/**/*.html",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        marca: {
          50: "#eef8fb",
          100: "#d5eef6",
          200: "#aedceb",
          300: "#7cc3da",
          400: "#43a3c4",
          500: "#008ab9",
          600: "#00749d",
          700: "#005d7e",
          800: "#0b3a4a",
          900: "#082a36",
        },
        papel: "#f4f7f8",
        tinta: "#1f2a30",
      },
      fontFamily: {
        sans: [
          '"Segoe UI"',
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Roboto",
          "sans-serif",
        ],
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "Consolas",
          "Liberation Mono",
          "monospace",
        ],
      },
      boxShadow: {
        tarjeta:
          "0 1px 2px rgba(8, 42, 54, 0.06), 0 8px 24px -16px rgba(8, 42, 54, 0.35)",
      },
    },
  },
  plugins: [],
};
