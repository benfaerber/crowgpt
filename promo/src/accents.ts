/**
 * The Accents page's data, typed. tools/build_accents.py writes accents.json
 * from experiments 0326, 0331 and 0344; nothing here is measured in the browser.
 */

import document from "./accents.json";

export type Tone = "lower" | "middle" | "higher";

export interface Place {
  key: string;
  name: string;
  short: string;
  tone: Tone;
  people: number;
  mean: number;
  p10: number;
  p25: number;
  p75: number;
  p90: number;
  x: number;
  y: number;
}

export interface Hexagon {
  x: number;
  y: number;
  hz: number;
  shift: number;
  people: number;
  place: string;
  where: string;
}

interface Accents {
  box: number[];
  size: number;
  average: number;
  land: string;
  neighbours: string;
  lakes: string;
  places: Place[];
  hexagons: Hexagon[];
}

export const ACCENTS = document as Accents;

export const TONE_WORDS: Record<Tone, string> = {
  lower: "lower than average",
  middle: "about average",
  higher: "higher than average",
};

export const TONE_SHORT: Record<Tone, string> = { lower: "lower", middle: "average", higher: "higher" };

/** Semitones at which the map's colour stops growing, either way. */
const FULL = 1.2;

export function semitonesFrom(hz: number): number {
  return 12 * Math.log2(hz / ACCENTS.average);
}

export function hertzAt(semitones: number): number {
  return Math.round(ACCENTS.average * 2 ** (semitones / 12));
}

export const SCALE_ENDS = { low: hertzAt(-FULL), high: hertzAt(FULL) };

/**
 * Pitch is a polarity, lower or higher than the continent's average, so the
 * colour runs from one hue through a neutral middle to the other. The page's
 * two series colours are the poles.
 */
export function pitchColour(semitones: number): string {
  const share = Math.min(1, Math.abs(semitones) / FULL) * 100;
  const pole = semitones < 0 ? "--accent-low" : "--accent-high";
  return `color-mix(in oklab, var(${pole}) ${share.toFixed(0)}%, var(--accent-mid))`;
}

export function grouped(n: number): string {
  return n.toLocaleString("en-US");
}
