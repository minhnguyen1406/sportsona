<script lang="ts">
  /**
   * The small avatar for tables and lists: the short code on a neutral tile
   * with a bar in the team's colour. Below 32px there is no room for three
   * letters, so it drops to the first one. Works for a driver or a team, in
   * any sport — the code and the colour are the only inputs.
   */
  import { NEUTRAL } from '$lib/art/color';
  import { cn } from '$lib/utils';

  interface Props {
    code: string;
    color?: string | null;
    /** Edge length in px. */
    size?: 24 | 32 | 40 | 56;
    /** Someone the signed-in user follows: gets the view's rose ring. */
    followed?: boolean;
    class?: string;
  }

  let { code, color = null, size = 40, followed = false, class: className }: Props = $props();

  const text = $derived(size < 32 ? code.slice(0, 1) : code.slice(0, 3));
</script>

<span
  class={cn('tile', className)}
  class:followed
  style:width="{size}px"
  style:height="{size}px"
  style:font-size="{size < 32 ? 11 : Math.round(size * 0.28)}px"
  style:border-radius="{Math.round(size * 0.25)}px"
  aria-hidden="true"
>
  {text.toUpperCase()}
  <span class="bar" style:background={color ?? NEUTRAL} style:height="{Math.max(3, Math.round(size * 0.1))}px"></span>
</span>

<style>
  .tile {
    position: relative;
    flex: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    background: hsl(var(--muted));
    color: hsl(var(--foreground));
    font-weight: 900;
    letter-spacing: -0.01em;
    line-height: 1;
  }
  .bar {
    position: absolute;
    left: 0;
    bottom: 0;
    width: 100%;
  }
  .followed {
    box-shadow: 0 0 0 2px var(--sp-rose-500);
  }
</style>
