---
name: Civic Intelligence Interface
colors:
  surface: '#f7f9ff'
  surface-dim: '#ccdcee'
  surface-bright: '#f7f9ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#edf4ff'
  surface-container: '#e2efff'
  surface-container-high: '#daeafc'
  surface-container-highest: '#d4e4f6'
  on-surface: '#0d1d2a'
  on-surface-variant: '#5a413e'
  inverse-surface: '#233240'
  inverse-on-surface: '#e7f2ff'
  outline: '#8e706d'
  outline-variant: '#e2beba'
  surface-tint: '#b32926'
  primary: '#b32926'
  on-primary: '#ffffff'
  primary-container: '#fe5f55'
  on-primary-container: '#630006'
  inverse-primary: '#ffb4ac'
  secondary: '#4a6173'
  on-secondary: '#ffffff'
  secondary-container: '#cde6fb'
  on-secondary-container: '#506779'
  tertiary: '#446085'
  on-tertiary: '#ffffff'
  tertiary-container: '#7b97bf'
  on-tertiary-container: '#0d2f51'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#ffdad6'
  primary-fixed-dim: '#ffb4ac'
  on-primary-fixed: '#410002'
  on-primary-fixed-variant: '#900b11'
  secondary-fixed: '#cde6fb'
  secondary-fixed-dim: '#b2c9de'
  on-secondary-fixed: '#041e2d'
  on-secondary-fixed-variant: '#33495a'
  tertiary-fixed: '#d3e4ff'
  tertiary-fixed-dim: '#acc8f3'
  on-tertiary-fixed: '#001c38'
  on-tertiary-fixed-variant: '#2b486c'
  background: '#f7f9ff'
  on-background: '#0d1d2a'
  surface-variant: '#d4e4f6'
typography:
  display-lg:
    fontFamily: Archivo Narrow
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.1'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Archivo Narrow
    fontSize: 32px
    fontWeight: '700'
    lineHeight: '1.2'
  headline-lg-mobile:
    fontFamily: Archivo Narrow
    fontSize: 28px
    fontWeight: '700'
    lineHeight: '1.2'
  headline-md:
    fontFamily: Archivo Narrow
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.3'
  body-lg:
    fontFamily: Archivo Narrow
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.5'
  body-md:
    fontFamily: Archivo Narrow
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.5'
  label-md:
    fontFamily: Archivo Narrow
    fontSize: 14px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: 0.05em
  label-sm:
    fontFamily: Archivo Narrow
    fontSize: 12px
    fontWeight: '500'
    lineHeight: '1.2'
spacing:
  base: 4px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
  gutter: 24px
  margin-mobile: 16px
  margin-desktop: 64px
---

## Brand & Style

This design system is engineered for the modern civic landscape—a high-density, information-rich environment where clarity is paramount and urgency is balanced with institutional reliability. The brand personality is **authoritative, analytical, and alert**. It targets policy analysts, urban planners, and civic-minded citizens who require a data-forward interface that feels both contemporary and rigorous.

The visual style is **High-Contrast Editorial**. It leans into a structured, news-media aesthetic characterized by bold typographic hierarchies, clear grid-based alignments, and a punchy, functional use of color. By combining the "unrefined" efficiency of archival data with the slickness of modern SaaS, this design system creates an atmosphere of "urgent intelligence."

## Colors

The palette is anchored by **Bittersweet (#FE5F55)**, used strategically for primary actions, critical data alerts, and brand accents to command attention. **Ghost White (#F7F7FF)** serves as the primary canvas, providing a crisp, clinical backdrop that ensures maximum legibility. 

**Columbia Blue (#BDD5EA)** is utilized for secondary surface areas, such as sidebar containers, table headers, and data visualization backgrounds, creating a calm contrast to the energetic primary red. **Payne's Gray (#495867)** serves as the core neutral for text and iconography, ensuring AA/AAA contrast ratios against the lighter surfaces.

## Typography

This design system exclusively uses **Archivo Narrow** to reinforce its editorial and data-dense character. The condensed nature of the typeface allows for high information density without sacrificing legibility. 

- **Headlines:** Use Bold weights for primary navigation and article titles. Negative letter-spacing is applied to display sizes to create a "tight" headlines aesthetic common in news media.
- **Labels:** Small caps and increased letter-spacing are used for metadata, table headers, and secondary navigation elements to provide a distinct visual texture from body copy.
- **Body:** Standard weights are used with generous line heights to ensure readability in long-form reports or complex data descriptions.

## Layout & Spacing

The layout follows a **Rigid Editorial Grid**. It uses a 12-column system for desktop and a 4-column system for mobile. 

- **Columns & Gutters:** Gutters are fixed at 24px to maintain a strict vertical rhythm. 
- **Margins:** Large horizontal margins on desktop (64px) focus the user's eye on the central content, mimicking a newspaper or report layout.
- **Rhythm:** A 4px baseline grid is used to align all components. Spacing between major sections should utilize the 'xl' (48px) token to prevent the data-heavy interface from feeling cluttered.

## Elevation & Depth

To maintain the "flat editorial" aesthetic, this design system avoids soft ambient shadows. Instead, depth is communicated through **Tonal Layering and Bold Outlines**:

- **Tier 1 (Surface):** Ghost White (#F7F7FF) is the base layer.
- **Tier 2 (Containers):** Columbia Blue (#BDD5EA) is used to group related content, such as widgets or sidebars.
- **Tier 3 (Interactive):** Elements that sit "above" the content (like dropdowns or modals) use a 1px solid border of Payne's Gray (#495867) with a hard 4px offset shadow in the same color for a "brutalist" pop.
- **Separators:** Use 1px or 2px horizontal rules in Glaucous (#577399) to divide content sections, reinforcing the column-based layout.

## Shapes

The shape language is strictly **Sharp (0px)**. All buttons, cards, input fields, and containers utilize right angles. This reinforces the institutional and technical feel of the system, suggesting precision and structural integrity. 

- **Hard Edges:** No corner rounding is permitted on any UI element.
- **Visual Weight:** Interactive elements rely on stroke thickness (e.g., 2px borders) rather than curves to denote presence.

## Components

### Buttons
- **Primary:** Solid Bittersweet (#FE5F55) background with white text. High-impact, sharp corners.
- **Secondary:** Transparent background with a 2px Bittersweet border. 
- **Tertiary/Ghost:** Text-only in Payne's Gray, underlining on hover.

### Cards
- Cards utilize a 1px border in Glaucous (#577399). 
- For "Featured" content, use a Columbia Blue (#BDD5EA) background to lift the card from the Ghost White surface.

### Input Fields
- Underline-style inputs or fully boxed with a 1px Payne's Gray border.
- Active states transition the border color to Bittersweet.
- Labels are always placed above the field in `label-md` style.

### Data Elements
- **Chips/Tags:** Solid Columbia Blue with dark navy text for neutral data. Use Bittersweet backgrounds for "Alert" or "Active" statuses.
- **Lists:** High-contrast rows separated by 1px rules. Use alternating row tints (Ghost White and a 5% tint of Columbia Blue) for long tables.

### Progress & Status
- Use Bittersweet for "In Progress" or "Alert."
- Use Payne's Gray for "Complete" or "Historical" data to keep the focus on active civic tasks.