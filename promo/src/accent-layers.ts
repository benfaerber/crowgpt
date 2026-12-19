/**
 * What the Accents map can show. Pitch, roughness and a model's guesses are
 * drawn on the same hexagons with the same two colours, so a layer is
 * everything that changes between them: the colour of a hexagon, the words
 * for its value, the scale's labels, the heading over the map and what a
 * reader should not take from it.
 *
 * The model layers are not measurements. West or East is the chance of West
 * a model gives the recordings around a hexagon from BirdNET's fingerprint of
 * their calls (experiments 0349 and 0621), each state scored by a model that
 * never heard it. One dial makes every place a blend of two ends, so three
 * more layers break it down (experiment 0623, audited): the chance of
 * California, of the interior West and of the Pacific Northwest coast, from
 * a model asked which of six regions a crow is from. Each says under its
 * scale what the audit found the layer cannot be read for. Layers that share
 * a group share one pill above the map and are chosen between on a second
 * row.
 *
 * A layer can doubt a place. The pitch meter and a second estimate disagree
 * on half the Pacific Northwest coast's calls (experiment 0345), so the pitch
 * layer draws that coast striped and says its pitch is not settled.
 */

import {
  ACCENTS,
  Hexagon,
  LIKE_FULL,
  Place,
  ROUGH_FULL,
  SCALE_ENDS,
  TONE_SHORT,
  WEST_FULL,
  likeColour,
  pitchColour,
  roughColour,
  roughWords,
  semitonesFrom,
  westColour,
  westWords,
} from "./accents";

export const UNSETTLED_PITCH = "coast";

function striped(colour: string): string {
  return `repeating-linear-gradient(45deg, ${colour} 0 3px, transparent 3px 6px)`;
}

export interface Layer {
  readonly key: string;
  readonly label: string;
  /** The pill above the map this layer sits under; layers that share one are chosen between on a second row. */
  readonly group: string;
  /** Its heading in the table, where no pill says which group it belongs to. */
  readonly column: string;
  /** A magnitude from nothing upward, drawn in one hue, and not a polarity between two. */
  readonly rising: boolean;
  readonly title: string;
  readonly subject: string;
  readonly ticks: [string, string, string];
  readonly caution: string;
  doubts(place: string): boolean;
  colour(hexagon: Hexagon): string;
  reading(hexagon: Hexagon): string;
  placeColour(place: Place): string;
  placeNote(place: Place): string;
}

class PitchLayer implements Layer {
  readonly key = "pitch";
  readonly label = "Pitch";
  readonly group = "pitch";
  readonly column = "Pitch";
  readonly rising = false;
  readonly title = "How high crows caw, place by place";
  readonly subject = "crow call pitch";
  readonly ticks: [string, string, string] = [
    `${SCALE_ENDS.low} Hz or lower`,
    `${ACCENTS.average} Hz, the average`,
    `${SCALE_ENDS.high} Hz or higher`,
  ];
  readonly caution = "Striped: the Northwest coast, where two ways of measuring pitch disagree.";

  doubts(place: string): boolean {
    return place === UNSETTLED_PITCH;
  }

  colour(hexagon: Hexagon): string {
    return pitchColour(hexagon.shift);
  }

  reading(hexagon: Hexagon): string {
    return this.doubts(hexagon.place) ? `${hexagon.hz} Hz on the meter · not settled` : `${hexagon.hz} Hz`;
  }

  placeColour(place: Place): string {
    const colour = pitchColour(semitonesFrom(place.mean));
    return this.doubts(place.key) ? striped(colour) : colour;
  }

  placeNote(place: Place): string {
    return this.doubts(place.key) ? "pitch not settled" : `${place.mean} Hz · ${TONE_SHORT[place.tone]}`;
  }
}

class RoughLayer implements Layer {
  readonly key = "rough";
  readonly label = "Roughness";
  readonly group = "rough";
  readonly column = "Roughness";
  readonly rising = false;
  readonly title = "How rough crows caw, place by place";
  readonly subject = "how rough crow calls are";
  readonly ticks: [string, string, string] = [
    `${ROUGH_FULL} dB rougher or more`,
    "the average",
    `${ROUGH_FULL} dB cleaner or more`,
  ];
  readonly caution = "Read it as three regions. Inside the East the shades are not a pattern that repeats.";

  doubts(): boolean {
    return false;
  }

  colour(hexagon: Hexagon): string {
    return roughColour(hexagon.rasp);
  }

  reading(hexagon: Hexagon): string {
    return roughWords(hexagon.rasp);
  }

  placeColour(place: Place): string {
    return roughColour(place.rasp);
  }

  placeNote(place: Place): string {
    return roughWords(place.rasp);
  }
}

class WestLayer implements Layer {
  readonly key = "west";
  readonly label = "West or East";
  readonly group = "model";
  readonly column = "Model: West or East";
  readonly rising = false;
  readonly title = "How western crows sound to a model, place by place";
  readonly subject = "how western crow calls sound to a model";
  readonly ticks: [string, string, string] = [
    `${Math.round((0.5 + WEST_FULL) * 100)}% West or more`,
    "50%, could be either",
    `${Math.round((0.5 - WEST_FULL) * 100)}% West or less`,
  ];
  readonly caution =
    "A model's guess, not a measurement. Each state is coloured by a model that never heard a recording from it.";

  doubts(): boolean {
    return false;
  }

  colour(hexagon: Hexagon): string {
    return westColour(hexagon.west);
  }

  reading(hexagon: Hexagon): string {
    return westWords(hexagon.west);
  }

  placeColour(place: Place): string {
    return westColour(place.west);
  }

  placeNote(place: Place): string {
    return westWords(place.west);
  }
}

type Region = "california" | "interior" | "coast";

/** How much a place sounds like one of three western regions, to a model asked which of six a crow is from. */
class LikeLayer implements Layer {
  readonly group = "model";
  readonly rising = true;
  readonly column: string;
  readonly title: string;
  readonly subject: string;
  readonly ticks: [string, string, string] = [
    "0% chance",
    `${Math.round(LIKE_FULL * 50)}%`,
    `${Math.round(LIKE_FULL * 100)}% or more`,
  ];
  readonly caution: string;

  constructor(
    readonly key: Region,
    readonly label: string,
    private readonly name: string,
    private readonly short: string,
    aside: string,
  ) {
    this.caution = `A model's guess, not a measurement. ${aside}A coin among six regions would say 17% everywhere.`;
    this.column = `Model: ${label}`;
    this.title = `Where crows sound like ${name} to a model`;
    this.subject = `how much crow calls sound like ${name} to a model`;
  }

  doubts(): boolean {
    return false;
  }

  private words(chance: number): string {
    return `${Math.round(chance * 100)}% chance of ${this.name}`;
  }

  colour(hexagon: Hexagon): string {
    return likeColour(hexagon[this.key]);
  }

  reading(hexagon: Hexagon): string {
    return this.words(hexagon[this.key]);
  }

  placeColour(place: Place): string {
    return likeColour(place[this.key]);
  }

  /** Short enough to sit in a place's pill; the heading over the map says the rest. */
  placeNote(place: Place): string {
    return `${Math.round(place[this.key] * 100)}% ${this.short}`;
  }
}

export const LAYERS: Layer[] = [
  new PitchLayer(),
  new RoughLayer(),
  new WestLayer(),
  new LikeLayer("california", "California", "California", "California", ""),
  new LikeLayer(
    "interior",
    "Interior West",
    "the interior West",
    "interior West",
    "It is faint everywhere, and the scale is not stretched to hide that. ",
  ),
  new LikeLayer(
    "coast",
    "Northwest coast",
    "the Northwest coast",
    "Northwest coast",
    "It is strong from the Columbia River north; Oregon's coast sounds as much like California. ",
  ),
];

/** One pill above the map, and the layers under it. */
export interface LayerGroup {
  readonly key: string;
  readonly label: string;
  /** What the second row is choosing between, said before its pills. */
  readonly asks: string;
  readonly layers: Layer[];
}

const GROUP_WORDS: Record<string, [string, string]> = {
  pitch: ["Pitch", ""],
  rough: ["Roughness", ""],
  model: ["Model", "Asked:"],
};

export const GROUPS: LayerGroup[] = Object.entries(GROUP_WORDS).map(([key, [label, asks]]) => ({
  key,
  label,
  asks,
  layers: LAYERS.filter((layer) => layer.group === key),
}));
