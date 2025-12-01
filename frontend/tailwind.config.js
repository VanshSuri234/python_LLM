export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        glass: 'rgba(255,255,255,0.15)'
      },
      backdropBlur: {
        xs: '2px'
      }
    }
  },
  plugins: []
}
