/**
 * Turning a season's record into the 0..1 scores the art draws.
 *
 * Every piece of athlete art (the name, the kit) is driven by the same list of
 * scores, one per race, where 1 is the best possible result and 0 is no
 * result. Keeping the mapping here means a new sport only has to supply its
 * own "how good was this result" function.
 */

import type { ConstructorRound, DriverRound } from '$lib/api';

/** P1 → 1, P20 → 0.05, not classified (retired, disqualified) → 0. */
export function finishScores(rounds: DriverRound[]): number[] {
  return rounds.map((r) => (r.classified && r.position ? Math.max(0, (21 - r.position) / 20) : 0));
}

/** A team's round against a 1-2 finish (25 + 18 points), capped at 1 for sprint weekends. */
export function teamScores(rounds: ConstructorRound[]): number[] {
  return rounds.map((r) => Math.min(1, r.points / 43));
}

/**
 * Squeeze `scores` onto `n` slots by averaging consecutive runs — how a
 * 24-race season fits a 7-letter name. Slots outnumbering scores repeat the
 * nearest score, so a short season still fills a long name.
 */
export function bucket(scores: number[], n: number): number[] {
  if (scores.length === 0 || n <= 0) return [];
  const out: number[] = [];
  for (let i = 0; i < n; i++) {
    const from = Math.floor((i * scores.length) / n);
    const to = Math.max(from + 1, Math.floor(((i + 1) * scores.length) / n));
    let total = 0;
    for (let j = from; j < to; j++) total += scores[j];
    out.push(total / (to - from));
  }
  return out;
}

/** Three-letter code for a team: "McLaren" → MCL, "Red Bull" → RED, "RB F1 Team" → RB. */
export function teamCode(name: string): string {
  const first = name.trim().split(/\s+/)[0] ?? '';
  return first.slice(0, 3).toUpperCase();
}
