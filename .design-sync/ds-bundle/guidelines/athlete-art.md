# Athlete and team art

How Sportsona pictures a driver, a player or a team. Settled December 2026
after exploring ten directions (canvas: "Sportsona Athlete Art").

## The principle: the picture is made of facts

An athlete's art never tries to look like the person. Every drawn version that
did made a claim that could be wrong: a head colour read as skin tone, a team-
coloured helmet read as the driver's own helmet design, a cartoon face read as
generic. What is always true, in every sport and every season, is:

- the **name**
- the **side they represent** that season, and its colour (a team, or a country
  in individual sports)
- a **number**, in sports that have one
- the **record**

The art is built only from those. It is therefore correct for any season back
to 1950, updates itself when a driver changes team or a team repaints, and
needs no likeness, licence or redrawing.

**Never draw:** faces, skin tones, hair, real liveries, sponsor marks, official
team logos, or a driver's personal helmet design.

## The three pieces

| Piece | Where | Size |
|---|---|---|
| Name as art | Top of a driver or team page | Full width of the header |
| The kit | Cards, profile headers | 120–260px square |
| Avatar tile | Tables, lists, search results | 24–56px square |

### 1. Name as art

The family name (or team name) set large in Figtree, upper case. Each letter
stands for a consecutive stretch of the season, and both of these follow the
average result of that stretch:

- **Weight** runs the whole Figtree axis, 300 to 900.
- **Lift** raises the letter off a shared floor line, up to 0.53em.

The letter covering the best stretch takes the team colour; the rest are
`--foreground`. A thin floor line (`--border`, 3px) sits under the word so the
lift is readable.

- Scores are 0..1 per race. For F1 a finish is `(21 − position) / 20`, and a
  retirement or disqualification is 0. A team's round is its points against a
  1-2 finish (43).
- Map 0.3..1 onto the full weight and lift range. Anything under 0.3 is "a bad
  day"; without the stretch every midfield season renders as "fairly bold".
- A name longer than the season repeats scores; a shorter one averages them.
- No record yet: set the name plainly at weight 800. Do not invent a shape.
- It is still the page's real heading: an `<h1>` labelled with the plain name,
  with the decorated letters hidden from assistive technology.
- Caption underneath, eyebrow style: what the letters measure and the season.

### 2. The kit

A team is the **front** of its kit; a player is the **back** of the same kit,
with their name across the shoulders and their number below. One drawing shows
both, and shows that the player belongs to the team.

The record is **woven in**: a row of rounded bars, one per race, taller for a
better result. Bars are a deeper tone of the kit colour; the best result takes
the kit's contrast colour. Two team-mates in the same colour wear different
kits.

Each sport has one outline. Everything else is shared.

| Sport | Outline | Notes |
|---|---|---|
| Racing | Top half of a race suit | Long sleeves with a stripe down each arm, stand collar, shoulder straps, wrist cuffs, belt. Front adds a zip line and one blank chest patch. Not a T-shirt, and no legs. |
| Basketball | Vest | Bars along the hem. |
| Individual sports (tennis, golf) | The equipment, not clothing | Players wear their own clothes, so a kit would be invented. Tennis: a racket in the country's colour, the record in the strings. |

- The front carries the team's short code on the chest and a small Sportsona
  mark where a kit maker's mark would go.
- Text on the kit is ink `#150724` or sand `#F3EEE2`, whichever contrasts more
  with the kit colour. Trim is the kit colour mixed 32% toward ink.
- The kit always sits on a fixed light window (Sand 200 on light, Sand 100 on
  dark) with an 18px radius, so dark team colours do not sink into Grape.
- It is generic by design. Never copy a real suit, shirt or sponsor layout.

### 3. Avatar tile

A square on `--muted` with the three-letter code in weight 900 and a bar in
the team's colour along the bottom (10% of the height, minimum 3px). Corner
radius is a quarter of the size. Below 32px there is no room for three
letters: show the first letter only.

Someone the signed-in user follows may get a 2px rose ring. That ring is the
view's one rose element, so do not combine it with a rose row highlight.

## Colour

- One colour is stored per team per season. Where a season has none, use the
  team's default; where a team is unknown, use Sand 600 `#5F5443`.
- A single colour rarely works on both themes (Mercedes cyan vanishes on Sand,
  Williams navy on Grape). When the colour is used as **text or a graphic on a
  card**, nudge it until it reaches 3:1 against that card: toward ink on light,
  toward sand on dark. When it is a **fill** (the kit, the tile's bar), use it
  as stored.
- Team colours are identity, not meaning. They never signal good or bad, and
  they never replace rose.

## Adding a sport

1. Decide what a 0..1 score is for one result in that sport.
2. Draw one kit outline (or, for an individual sport, one piece of equipment)
   in the same flat style: no outlines, no gradients, rounded joins.
3. Decide what goes in the number slot when the sport has no number: initials.

Nothing else changes.

## In the app

`NameArt.svelte`, `KitCard.svelte` and `EntityTile.svelte` in
`web/src/lib/components/`; scoring in `web/src/lib/art/record.ts`, colour rules
in `web/src/lib/art/color.ts`; data from `/api/v1/f1/drivers/{id}/identity` and
`/api/v1/f1/constructors/{id}/identity`.
