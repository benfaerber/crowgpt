/**
 * What the Accents map can show. Pitch and roughness are drawn on the same
 * hexagons with the same two colours, so a layer is everything that changes
 * between them: the colour of a hexagon, the words for its value, the scale's
 * labels, the heading over the map and what a reader should not take from it.
 *
 * A layer can doubt a place. The pitch meter and a second estimate disagree
 * on half the Pacific Northwest coast's calls (experiment 0345), so the pitch
 * layer draws that coast striped and says its pitch is not settled.
 */

import {
  ACCENTS,
  Hexagon,
  Place,
  ROUGH_FULL,
  SCALE_ENDS,
  TONE_SHORT,
  pitchColour,
  roughColour,
  roughWords,
  semitonesFrom,
} from "./accents";

export const UNSETTLED_PITCH = "coast";

function striped(colour: string): string {
  return `repeating-linear-gradient(45deg, ${colour} 0 3px, transparent 3px 6px)`;
}

export interface Layer {
  readonly key: string;
  readonly label: string;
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

export const LAYERS: Layer[] = [new PitchLayer(), new RoughLayer()];
