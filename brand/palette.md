# Plinth — brand & palette

Colors are pulled from the app icon (`plinth-icon.svg`): a gold gem on a violet plinth in a deep-indigo
field. Violet is the brand/primary, gold is the accent, indigo is the dark field, lavender is the surface
tint. Mirror Spoolwise's setup: **shadcn/ui + Tailwind, CSS variables, dark-mode first.**

## Core colors (from the icon)
| Token | Hex | HSL | Role |
|---|---|---|---|
| Violet | `#6E4BFF` | `252 100% 65%` | primary / brand |
| Indigo (deep) | `#2A1560` | `257 64% 23%` | dark field, icon gradient top |
| Indigo (bright) | `#5A34C8` | `255 59% 49%` | icon gradient bottom |
| Gold | `#FFB23E` | `36 100% 62%` | accent (CTAs, highlights) |
| Soft gold | `#FFD27A` | `40 100% 74%` | accent-soft / hover |
| Lavender | `#C3B2FF` | `253 100% 85%` | light surface tint, plinth top |

**Brand gradient** (icon background): `linear-gradient(180deg, #2A1560 0%, #5A34C8 100%)`.

## shadcn CSS variables (starting point — tune when the SPA exists)
```css
:root {
  --background: 250 40% 99%;
  --foreground: 257 45% 12%;
  --card: 0 0% 100%;
  --card-foreground: 257 45% 12%;
  --primary: 252 100% 65%;          /* violet */
  --primary-foreground: 0 0% 100%;
  --accent: 36 100% 62%;            /* gold */
  --accent-foreground: 30 70% 18%;
  --secondary: 253 100% 96%;        /* lavender tint */
  --secondary-foreground: 255 45% 25%;
  --muted: 250 30% 95%;
  --muted-foreground: 255 12% 45%;
  --border: 252 30% 90%;
  --ring: 252 100% 65%;
  --radius: 0.75rem;
}
.dark {
  --background: 257 35% 9%;         /* deep indigo field */
  --foreground: 250 40% 96%;
  --card: 257 30% 13%;
  --card-foreground: 250 40% 96%;
  --primary: 252 100% 70%;
  --primary-foreground: 257 45% 12%;
  --accent: 36 100% 62%;
  --accent-foreground: 30 70% 14%;
  --secondary: 255 30% 20%;
  --secondary-foreground: 250 40% 92%;
  --muted: 255 25% 18%;
  --muted-foreground: 250 18% 65%;
  --border: 255 25% 22%;
  --ring: 252 100% 70%;
}
```

## Assets
- `plinth-icon.svg` — full app icon (rounded-square, indigo field). Use for favicon, PWA, app store.
- `plinth-mark.svg` — transparent gem-on-plinth, no field. Use in the navbar and on light surfaces.

## Don't
- Don't put gold text on the indigo field (low contrast) — use lavender/white for text, reserve gold for
  fills/accents.
- Don't introduce a third brand hue; violet + gold is the whole identity.
