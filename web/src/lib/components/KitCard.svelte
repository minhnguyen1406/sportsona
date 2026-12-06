<script lang="ts">
  /**
   * The kit: a team is the front of its race top, a driver is the back of the
   * same top with their name and number. The row of bars above the belt is
   * the season's record, one bar per race, so two team-mates in the same
   * colour still wear different tops.
   *
   * The drawing is the top half of a race suit (long sleeves, arm stripes,
   * stand collar, shoulder straps, belt). It is deliberately generic: no real
   * livery, sponsor or personal design is copied — colour, name, number and
   * record are the only things it claims, and all four are data.
   *
   * It sits on a fixed light "window" in both themes so the drawing reads the
   * same on Sand and on Grape.
   */
  import { inkOn, NEUTRAL, trimOf } from '$lib/art/color';
  import { cn } from '$lib/utils';

  interface Props {
    side: 'front' | 'back';
    /** Team colour "#RRGGBB"; falls back to a neutral. */
    color?: string | null;
    /** Front: the team's short code. Back: the driver's number (or code). */
    label: string;
    /** Back only: the driver's family name. */
    name?: string;
    /** One 0..1 score per race, in order (see lib/art/record.ts). */
    scores: number[];
    /** Accessible description, e.g. "Charles Leclerc, Ferrari, number 16". */
    alt: string;
    class?: string;
  }

  let { side, color = null, label, name = '', scores, alt, class: className }: Props = $props();

  const fill = $derived(color ?? NEUTRAL);
  const ink = $derived(inkOn(fill));
  const trim = $derived(trimOf(fill));
  const front = $derived(side === 'front');

  // Bars span the torso (x 66..174) and stand on the belt line (y 196).
  const bars = $derived.by(() => {
    if (scores.length === 0) return [];
    const [x0, x1, floor, lift] = [66, 174, 196, 38];
    const slot = (x1 - x0) / scores.length;
    const peak = Math.max(...scores);
    return scores.map((s, i) => {
      const height = 5 + s * lift;
      return { x: x0 + i * slot + slot * 0.18, y: floor - height, width: slot * 0.64, height, peak: s === peak && peak > 0 };
    });
  });

  // Long numbers and codes need to shrink to stay on the torso.
  const labelSize = $derived(front ? (label.length > 3 ? 30 : 38) : label.length > 2 ? 44 : 64);
</script>

<div class={cn('kit', className)}>
  <svg viewBox="0 0 240 240" role="img" aria-label={alt}>
    <path d="M96 30 L144 30 L196 52 C206 58 210 70 212 82 L228 196 L204 208 L180 100 L180 220 C180 224 177 226 174 226 L66 226 C63 226 60 224 60 220 L60 100 L36 208 L12 196 L28 82 C30 70 34 58 44 52 Z" fill={fill} />
    <!-- cuffs, shoulder straps, belt -->
    <path d="M12 196 L36 208 L38.5 197 L13.5 185 Z M228 196 L204 208 L201.5 197 L226.5 185 Z M52 49 L86 35 L89 43 L55 57 Z M188 49 L154 35 L151 43 L185 57 Z M60 200 H180 V213 H60 Z" fill={trim} />
    <!-- arm stripes -->
    <path d="M203 66 L222 180 L214 184 L196 70 Z M37 66 L18 180 L26 184 L44 70 Z" fill={ink} />
    {#if front}
      <path d="M119 44 H121 V200 H119 Z" fill={trim} />
      <path d="M72 62 h26 a3 3 0 0 1 3 3 v8 a3 3 0 0 1 -3 3 h-26 a3 3 0 0 1 -3 -3 v-8 a3 3 0 0 1 3 -3 Z" fill={ink} />
      <path d="M94 30 C94 15 146 15 146 30 L146 37 C138 42 128 44 122 44 L120 38 L118 44 C112 44 102 42 94 37 Z" fill={ink} />
      <!-- The Rise sits where a kit maker's mark would. -->
      <g transform="translate(140 52) scale(.42)" fill={ink}>
        <rect x="13" y="39" width="9" height="14" rx="4.5" />
        <rect x="27" y="30" width="9" height="23" rx="4.5" />
        <rect x="41" y="25" width="9" height="28" rx="4.5" />
        <circle cx="45.5" cy="14" r="6" />
      </g>
    {:else}
      <path d="M94 30 C94 15 146 15 146 30 L146 37 C132 44 108 44 94 37 Z" fill={ink} />
    {/if}
    {#each bars as b, i (i)}
      <rect x={b.x} y={b.y} width={b.width} height={b.height} rx={b.width / 2} fill={b.peak ? ink : trim} />
    {/each}
    {#if front}
      <text x="120" y="142" class="big" font-size={labelSize} fill={ink}>{label}</text>
    {:else}
      <text x="120" y="78" class="name" fill={ink}>{name}</text>
      <text x="120" y="146" class="big" font-size={labelSize} fill={ink}>{label}</text>
    {/if}
  </svg>
</div>

<style>
  .kit {
    aspect-ratio: 1;
    border-radius: 18px;
    overflow: hidden;
    /* Sand 200 on light; on dark a fixed Sand 100 so the drawing keeps a
       light ground and dark team colours don't sink into Grape. */
    background: hsl(var(--muted));
  }
  :global(.dark) .kit {
    background: var(--sp-sand-100);
  }
  svg {
    display: block;
    width: 100%;
    height: 100%;
  }
  text {
    font-family: 'Figtree', system-ui, sans-serif;
    text-anchor: middle;
  }
  .big {
    font-weight: 900;
    letter-spacing: -0.045em;
    font-variant-numeric: tabular-nums;
  }
  .name {
    font-size: 14px;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }
</style>
