<script lang="ts">
  /**
   * The name is the art. Each letter stands for a stretch of the season:
   * its weight (300–900, Figtree's whole axis) and its lift off the floor
   * both follow the average result of the races it covers, and the best
   * stretch takes the team colour. A driver in form reads bold and rising;
   * a slump reads thin and low.
   *
   * It is still the page's real heading: the element is an <h1> labelled with
   * the plain name, and the decorated letters are hidden from assistive tech.
   */
  import { bucket } from '$lib/art/record';
  import { NEUTRAL, readableOn } from '$lib/art/color';
  import { cn } from '$lib/utils';

  interface Props {
    name: string;
    /** One 0..1 score per race, in order (see lib/art/record.ts). */
    scores: number[];
    /** Team colour "#RRGGBB"; falls back to a neutral. */
    color?: string | null;
    class?: string;
  }

  let { name, scores, color = null, class: className }: Props = $props();

  // Scores below 0.3 are all "a bad day" — stretching 0.3..1 over the full
  // weight range is what makes a midfield season look different from a
  // title-winning one instead of both rendering as "fairly bold".
  const spread = (s: number) => Math.max(0, Math.min(1, (s - 0.3) / 0.7));

  const letters = $derived.by(() => {
    const chars = [...name];
    const slots = chars.filter((c) => c.trim()).length;
    const b = bucket(scores, slots);
    const peak = b.length ? Math.max(...b) : -1;
    let k = 0;
    return chars.map((ch) => {
      if (!ch.trim()) return { ch, space: true, weight: 800, lift: 0, peak: false };
      const raw = b[k++];
      // No record yet (a driver with no results this season): set the name
      // plainly rather than inventing a shape for it.
      if (raw === undefined) return { ch, space: false, weight: 800, lift: 0, peak: false };
      const s = spread(raw);
      return { ch, space: false, weight: Math.round(300 + s * 600), lift: s, peak: raw === peak };
    });
  });

  const base = $derived(color ?? NEUTRAL);
</script>

<h1
  aria-label={name}
  class={cn('name-art', className)}
  style:--n={[...name].length}
  style:--peak-light={readableOn(base, 'light')}
  style:--peak-dark={readableOn(base, 'dark')}
>
  <span class="word" aria-hidden="true">
    {#each letters as l, i (i)}
      {#if l.space}
        <span class="gap"></span>
      {:else}
        <span class="letter" class:peak={l.peak} style:font-weight={l.weight} style:--lift={l.lift}>{l.ch}</span>
      {/if}
    {/each}
  </span>
  <span class="floor" aria-hidden="true"></span>
</h1>

<style>
  .name-art {
    container-type: inline-size;
    margin: 0;
    display: block;
  }
  .word {
    display: flex;
    align-items: flex-end;
    text-transform: uppercase;
    line-height: 0.8;
    letter-spacing: -0.03em;
    /* Fill the width: an uppercase Figtree letter averages ~0.68em at these
       weights. Clamped so "Sainz" doesn't shout and "Hulkenberg" still fits. */
    font-size: clamp(2.25rem, calc(100cqw / (var(--n) * 0.68)), 5.5rem);
    /* Room for the tallest lift. */
    padding-top: 0.56em;
  }
  .letter {
    display: inline-block;
    transform: translateY(calc(var(--lift) * -0.53em));
  }
  .gap {
    width: 0.28em;
  }
  .peak {
    color: var(--peak-light);
  }
  :global(.dark) .peak {
    color: var(--peak-dark);
  }
  .floor {
    display: block;
    height: 3px;
    margin-top: 0.5rem;
    border-radius: 999px;
    background: hsl(var(--border));
  }
</style>
