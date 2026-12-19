/**
 * The Accents page's data, typed. tools/build_accents.py writes accents.json
 * from experiments 0326, 0331, 0344 and 0345, with the clip each place plays;
 * nothing here is measured in the browser.
 */

import document from "./accents.json";

export type Tone = "lower" | "middle" | "higher";

/** The Xeno-canto recording a place plays, and what its credit needs. */
export interface Clip {
  xc: string;
  by: string;
  where: string;
  licence: string;
  licenceUrl: string;
  hz: number;
  seconds: number;
}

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
  /** Decibels cleaner (above zero) or rougher (below) than the average recordist. */
  rasp: number;
  /** The chance of West, from 0 to 1, a model gives this place's recordings. */
  west: number;
  /** The chance, from 0 to 1, a six-region model gives each of three western regions. */
  california: number;
  interior: number;
  coast: number;
  x: number;
  y: number;
  clip: Clip;
}

export interface Hexagon {
  x: number;
  y: number;
  hz: number;
  shift: number;
  rasp: number;
  west: number;
  california: number;
  interior: number;
  coast: number;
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

/** The same for roughness, in decibels. */
export const ROUGH_FULL = 1.5;

/** How far from an even chance the model's guess is at full colour: 90% West or 90% East. */
export const WEST_FULL = 0.4;

/** Closer to the average than this, in decibels, and a place is called average. */
const ROUGH_MARGIN = 0.25;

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
  return poled(semitones / FULL);
}

/** Roughness is a polarity too: rougher or cleaner than the average. */
export function roughColour(decibels: number): string {
  return poled(decibels / ROUGH_FULL);
}

/**
 * The model's guess is a polarity as well. West takes the pole pitch and
 * roughness already give it, so the West is one colour on every layer.
 */
export function westColour(chance: number): string {
  return poled((0.5 - chance) / WEST_FULL);
}

export function westWords(chance: number): string {
  return `${Math.round(chance * 100)}% chance of West`;
}

/** The chance of one region at which a hexagon reaches full colour. A coin among six regions is 17%. */
export const LIKE_FULL = 0.5;

/** How much a place sounds like one western region: a magnitude, so one hue, the West's, from the neutral middle. */
export function likeColour(chance: number): string {
  return poled(-chance / LIKE_FULL);
}

function poled(share: number): string {
  const percent = Math.min(1, Math.abs(share)) * 100;
  const pole = share < 0 ? "--accent-low" : "--accent-high";
  return `color-mix(in oklab, var(${pole}) ${percent.toFixed(0)}%, var(--accent-mid))`;
}

export function roughWords(decibels: number): string {
  if (Math.abs(decibels) < ROUGH_MARGIN) return "about average";
  return `${Math.abs(decibels).toFixed(1)} dB ${decibels < 0 ? "rougher" : "cleaner"}`;
}

export function grouped(n: number): string {
  return n.toLocaleString("en-US");
}
