# RUN 4: new colour palette (Sem, 14-12-2026) — replaces the brand colours in docs/plan.md

The client wants a completely different palette. Replace EVERY colour on the site (CSS, inline SVG fills, theme-color meta, JSON-LD irrelevant). Gold/cream/brown must be gone entirely, including the warm rgba() tints (e.g. rgba(245,240,232,..), rgba(229,193,135,..), rgba(20,17,13,..), #2a2219, #15130f): rebuild them as neutral tints of the new colours.

## Palette
- **Raven Black `#0B090A`** = main colour: large background areas, nav (scrolled bar too), footer. ~60% of every page.
- **Powder Blue `#B3E1F2`** = secondary: light sections, cards, supporting surfaces. ~30%.
- **Poppy Red `#E60023`** = accent: buttons (primary CTA), important icons, small highlights (heading `<em>` word, stars, active states, focus ring, slider handle, step numbers). ~10%, SPARINGLY so the important actions stand out. Never red section backgrounds or big red text blocks.
- Text on dark: `#FFFFFF` (secondary text = white at ~70% opacity, never below 4.5:1 contrast). Text on blue: `#0B090A` (secondary = #0B090A at ~75%).

## Rules
1. Make the PAGE background Raven Black (body, hero, most sections). The former paper/sand light sections become either black sections or Powder Blue sections, chosen so each page alternates rhythmically and lands near 60/30/10. Typical: hero black, stats row blue, story black, aanpak blue cards on black, Everfit black, reviews blue section. Cards on black sections = Powder Blue with black text; cards on blue sections = Raven Black with white text. Choose whatever reads best, but every surface must be one of: black, blue, (red only for buttons/badges), white text/black text per the rules.
2. Lines/borders: on black = rgba(255,255,255,.14); on blue = rgba(11,9,10,.16). Hover on red buttons: `#C4001E`. Secondary/ghost buttons: outline in white on black, outline in black on blue (no red).
3. Contrast (WCAG AA): red `#E60023` text only for large/bold text (headings em, ≥ 18px bold) or icons on black; NEVER small red body text on blue (3.6:1 fails) — on blue sections the heading `<em>` is black with a red underline/marker instead. White on red buttons is fine (4.6:1). Check every combination; add a tiny contrast assert in the build or a test for the token pairs used.
4. Keep everything else (layout, type, content, components, behaviour) unchanged. Photos stay. Photo overlays/gradients become neutral black.
5. `theme-color` meta = #0B090A. Keep `<meta name="color-scheme" content="only light">` + `color-scheme: only light` (it stops browsers from auto-darkening; the site is designed dark by choice). Cookie banner, settings dialog, popup, forms (inputs: on black = #FFFFFF text on rgba(255,255,255,.06) with white/14 border, red focus ring; on blue = black text on white/60 bg), calculator, legal pages + side nav, before/after slider, video facades, Instagram tiles, blog cards, footer: all restyled.
6. Update the "Brand / look" section of docs/plan.md to the new palette (remove the old colours there).
7. Measure the distribution: add `scripts/palette.py` (run with `uv run --with pillow`) that classifies the pixels of the full-page desktop screenshots (excluding photos is not possible, so report raw: share near black / near blue / near red / other) for index, coaching, mijn-verhaal; print it. Aim: black clearly dominant, blue clearly second, red small (photos count as 'other'). Adjust section colours if blue or red is way off.

## Verify
python build.py, python -m unittest discover -s tests, node --test "js/*.test.js", node scripts/checks.mjs, screenshots of all pages desktop+mobile (+ cookie banner and popup), Read them and fix anything unreadable or off. Commit (explicit paths, git from repo root without -C), NEVER push. Report: commits, tests, palette shares per page, deviations.
