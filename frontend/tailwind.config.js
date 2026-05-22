/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    container: { center: true, padding: '1rem' },
    extend: {
      colors: {
        // Brand — violet/indigo
        brand: {
          50:  '#f5f3ff',
          100: '#ede9fe',
          200: '#ddd6fe',
          300: '#c4b5fd',
          400: '#a78bfa',
          500: '#8b5cf6',
          600: '#7c3aed',
          700: '#6d28d9',
          800: '#5b21b6',
          900: '#4c1d95',
          950: '#2e1065',
        },
        accent: {
          400: '#22d3ee',
          500: '#06b6d4',
          600: '#0891b2',
        },
        // Surfaces (dark UI)
        surface: {
          0:   '#020205',
          50:  '#070713',
          100: '#0b0b1a',
          200: '#111127',
          300: '#1a1a34',
          400: '#222244',
          500: '#2e2e58',
        },
        // Semantic
        success: { 400: '#34d399', 500: '#10b981', 600: '#059669' },
        warning: { 400: '#fbbf24', 500: '#f59e0b', 600: '#d97706' },
        danger:  { 400: '#f87171', 500: '#ef4444', 600: '#dc2626' },
        info:    { 400: '#60a5fa', 500: '#3b82f6', 600: '#2563eb' },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Menlo', 'Consolas', 'monospace'],
      },
      fontSize: {
        // 11/12/14/16/18/22/30/40/56 scale
        '2xs': ['0.6875rem', { lineHeight: '1rem' }],
        xs:    ['0.75rem',   { lineHeight: '1.1rem' }],
        sm:    ['0.875rem',  { lineHeight: '1.25rem' }],
        base:  ['1rem',      { lineHeight: '1.5rem' }],
        lg:    ['1.125rem',  { lineHeight: '1.6rem' }],
        xl:    ['1.375rem',  { lineHeight: '1.85rem' }],
        '2xl': ['1.875rem',  { lineHeight: '2.25rem', letterSpacing: '-0.01em' }],
        '3xl': ['2.5rem',    { lineHeight: '2.75rem', letterSpacing: '-0.015em' }],
        '4xl': ['3.5rem',    { lineHeight: '3.75rem', letterSpacing: '-0.02em' }],
      },
      borderRadius: { sm: '4px', DEFAULT: '8px', md: '8px', lg: '12px', xl: '16px', '2xl': '20px', '3xl': '28px' },
      boxShadow: {
        glow:        '0 0 32px rgba(139, 92, 246, 0.18), 0 0 64px rgba(139, 92, 246, 0.10)',
        'glow-lg':   '0 0 48px rgba(139, 92, 246, 0.30), 0 0 128px rgba(139, 92, 246, 0.18)',
        'glow-cyan': '0 0 32px rgba(6, 182, 212, 0.22), 0 0 96px rgba(6, 182, 212, 0.10)',
        elevated:    '0 12px 32px -8px rgba(0, 0, 0, 0.65), 0 4px 12px -4px rgba(0, 0, 0, 0.45)',
        soft:        '0 1px 0 0 rgba(255, 255, 255, 0.04) inset, 0 8px 24px -8px rgba(0, 0, 0, 0.5)',
      },
      backgroundImage: {
        'grid-soft':   'linear-gradient(rgba(139,92,246,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(139,92,246,0.04) 1px, transparent 1px)',
        'gradient-brand': 'linear-gradient(135deg, #7c3aed 0%, #06b6d4 100%)',
        'gradient-surface': 'linear-gradient(180deg, #0b0b1a 0%, #070713 100%)',
        'gradient-aurora':  'radial-gradient(800px circle at 0% 0%, rgba(124,58,237,0.18), transparent 40%), radial-gradient(600px circle at 100% 100%, rgba(6,182,212,0.10), transparent 40%)',
      },
      backgroundSize: { 'grid-soft': '32px 32px' },
      animation: {
        'pulse-slow':   'pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        shimmer:        'shimmer 2.2s linear infinite',
        'fade-in':      'fadeIn 200ms ease-out',
        'slide-up':     'slideUp 220ms cubic-bezier(0.16, 1, 0.3, 1)',
        'glow-pulse':   'glowPulse 2.8s ease-in-out infinite',
      },
      keyframes: {
        shimmer:   { '0%': { backgroundPosition: '-200% 0' }, '100%': { backgroundPosition: '200% 0' } },
        fadeIn:    { '0%': { opacity: 0 }, '100%': { opacity: 1 } },
        slideUp:   { '0%': { opacity: 0, transform: 'translateY(8px)' }, '100%': { opacity: 1, transform: 'translateY(0)' } },
        glowPulse: { '0%, 100%': { opacity: 0.6 }, '50%': { opacity: 1 } },
      },
      transitionTimingFunction: { brand: 'cubic-bezier(0.16, 1, 0.3, 1)' },
    },
  },
  plugins: [],
}
