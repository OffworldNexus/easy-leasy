---
description: "How easy-leasy's mascot was made, and how to use it."
---

# Cuckoo mascot artwork

easy-leasy's mascot is a **common cuckoo** (*Cuculus canorus*), drawn in the house style
of the Offworld Nexus birds: flat, geometric, 1960s airline poster.

![The cuckoo mascot](mascot.svg){ width=320 }

## Why a cuckoo

It's the bird which tells the time: the one in the clock comes out exactly when
something changes, and stays quiet otherwise. It is also known for making itself at home
in the nests of others, which is a kind of easy lease.

Tagline: **Small bird. Always on time.**

## Reference

Generated with **Nano Banana Pro** (`gemini-3-pro-image`), at 2K with a 1:1 ratio. There
were four candidates from the same prompt, two of them made with Nano Banana 3. The one
kept is [`mascot-reference.png`](mascot-reference.png), resized to 1024 × 1024.

??? quote "The prompt"

    Flat geometric illustration of a common cuckoo (Cuculus canorus), in the style of a 1960s Saul Bass airline travel poster and mid-century silkscreen prints. The bird is perched on a short diagonal branch, three-quarter profile facing right, alert, head raised, with its long rounded tail sweeping down and to the left.

    Anatomy must be unmistakably a common cuckoo: slender body, rounded head with no visible neck, short slightly down-curved pointed bill, dark with a yellow base, slightly open as if calling. Slate blue-grey head, throat, upper breast, back and long pointed folded wing. Clean cream-ivory belly crossed by a few bold, evenly spaced dark horizontal bars. Long dark slate graduated tail with a rounded end and a neat row of small white spots. Bright orange-yellow eye ring around a solid dark round pupil with a tiny white highlight. Short legs and simple feet in orange-yellow.

    Style: bold Saul Bass poster geometry. The bird is built from a few large shapes cut from circles, arcs, and straight diagonal cuts, like cut paper. Confident, slightly angular, iconic, simple enough to read as a logo. Feet are two simple wedge shapes gripping the branch, not detailed claws. Big flat colour shapes with crisp hard edges, exactly seven flat colours (slate blue, darker slate navy for the wing and tail, cream, white, near-black, orange-yellow, burnt orange) plus a warm brown branch. No gradients, no texture, no shading, no outlines, no strokes, no text, no border. Plain flat warm off-white background. The bird is centred, filling about two thirds of the square with a generous margin. Square 1:1 composition; the whole bird and branch sit inside the frame.

## Drawing

`mascot.svg` is drawn by hand over the reference: no automatic tracing, gradient, filter
or stroke. Shapes are layered instead of touching each other, because the background
shows through edges which only meet.

![Reference, 50% overlay and drawing](mascot-compare.png)

It departs from the reference on purpose in two places: the bill has flat colours instead
of gradients, and the sliver of the other wing in front of the breast is gone.

## Files

| File | Use |
| --- | --- |
| [`mascot.svg`](mascot.svg) | Full mascot, from 96 px high |
| [`mascot-head.svg`](mascot-head.svg) | Head in colours, from 16 px high |
| [`mascot-head-ink.svg`](mascot-head-ink.svg) | Head in a single colour, for light backgrounds. Used in the header of this site |
| [`mascot-head-paper.svg`](mascot-head-paper.svg) | Head in a single colour, for dark backgrounds. Used in the header of this site in dark mode |
| [`logo.svg`](logo.svg) | Head in a single colour, which follows the colour scheme |
| [`favicon.svg`](favicon.svg) | Head on a tile, with its renders `favicon-32.png`, `favicon.ico`, `apple-touch-icon.png` and `icon-512.png` |
| [`social-card.svg`](social-card.svg) | Preview for social networks, with its render `social-card.png` |
| `.github/brand/header-*.svg` | Banners of the README |

All of them contain copies of the shapes of `mascot.svg`: if it changes, update them too.

## Colours

| Colour | Hex | Where |
| --- | --- | --- |
| Navy | `#171c36` | Wing, tail, bars, upper bill, pupil |
| Slate | `#374a5d` | Wing coverts, top of the tail |
| Grey | `#687a8a` | Head and breast |
| Cream | `#f4ebcc` | Belly |
| Sand | `#dfd0b4` | Under the tail |
| Taupe | `#a3927a` | Far thigh |
| Amber | `#f7a32b` | Eye ring, lower bill, near leg |
| Ochre | `#d58222` | Far leg |
| Rust | `#ab5626` | Branch, inside of the bill |
| Paper | `#f8f0dd` | Spots of the tail, reflection in the eye |

On dark backgrounds, put the full mascot on a paper tile: its wing and tail would vanish.
Don't recolour it, flip it, or add shadows and outlines.
