/**
 * The data behind the Accents page, as tools/build_accents.py wrote it.
 *
 * Bundled like stats.json, so the page still asks no server for anything.
 * Nothing in it is finer than a 105 km hexagon.
 */

import document from "./accents.json";

export type Voice = "west" | "east" | "coast";

export interface Hexagon {
  x: number;
  y: number;
  hz: number;
  shift: number;
  people: number;
  voice: Voice;
  place: string;
}

export interface Region {
  name: string;
  voice: Voice;
  people: number;
  mean: number;
  p10: number;
  p25: number;
  p75: number;
  p90: number;
}

interface Accents {
  box: number[];
  size: number;
  average: number;
  land: string;
  neighbours: string;
  lakes: string;
  hexagons: Hexagon[];
  regions: Region[];
}

export const ACCENTS = document as Accents;

export const VOICE_NAMES: Record<Voice, string> = {
  west: "Western voice",
  east: "Eastern voice",
  coast: "Pacific Northwest coast",
};

export function grouped(n: number): string {
  return n.toLocaleString("en-US");
}
