/**
 * The Accents page's own script. The maps' hexagons and coastlines are bundled
 * data, so they load here and not in main.ts, which every page shares.
 */

import { AccentMap } from "./accent-map";
import { PlaceRanges } from "./accent-ranges";
import europeDoc from "./europe-map.json";
import ravenDoc from "./raven-map.json";
import { RegionLayer, RegionMap, RegionView, poledColour } from "./region-map";

new AccentMap({
  figure: document.querySelector("#accent-map-figure"),
  sky: document.querySelector("#accent-sky"),
  title: document.querySelector("#accent-sky-title"),
  subtitle: document.querySelector("#accent-sky-sub"),
  layers: document.querySelector("#accent-layers"),
  eras: document.querySelector("#accent-eras"),
  map: document.querySelector("#accent-map"),
  scale: document.querySelector("#accent-scale"),
  caution: document.querySelector("#accent-caution"),
  table: document.querySelector("#accent-map-table"),
  toggle: document.querySelector("#accent-map-toggle"),
  crow: document.querySelector("#accent-crow"),
  credit: document.querySelector("#accent-credit"),
}).render();

new PlaceRanges({
  chart: document.querySelector("#accent-ranges"),
  legend: document.querySelector("#accent-ranges-legend"),
  table: document.querySelector("#accent-ranges-table"),
  toggle: document.querySelector("#accent-ranges-toggle"),
}).render();

const europeView = europeDoc as unknown as RegionView;
const EUROPE_LAYERS: RegionLayer[] = [
  {
    key: "pitch",
    label: "Pitch",
    title: "European crow pitch, place by place",
    ticks: (v) => [
      `${Math.round(v.averageHz * 2 ** (-1.0 / 12))} Hz or lower`,
      `${v.averageHz} Hz, the average`,
      `${Math.round(v.averageHz * 2 ** (1.0 / 12))} Hz or higher`,
    ],
    caution: () =>
      "Exploratory octave-folded fundamental pitch (experiment 0628). Notice the drop runs across Carrion Crow from France/Iberia into Germany, not as a sharp wall at the dashed Elbe–Alpine hybrid line.",
    colour: (vals) => poledColour(vals.pitch / 1.0),
    reading: (vals) => `${vals.hz} Hz (${vals.pitch >= 0 ? "+" : ""}${vals.pitch.toFixed(1)} st)`,
    placeNote: (p) => `${p.values.hz} Hz`,
  },
  {
    key: "species",
    label: "Species mix",
    title: "Carrion Crow against Hooded Crow across Europe",
    ticks: () => ["100% Hooded Crow", "50 / 50 hybrid zone", "100% Carrion Crow"],
    caution: () =>
      "Share of recordings filed as Hooded Crow (blue) versus Carrion Crow (orange). Flip back to Pitch to see that the vocal cline does not match this sharp plumage boundary.",
    colour: (vals) => poledColour((0.5 - vals.hooded) / 0.5),
    reading: (vals) => `${Math.round(vals.hooded * 100)}% Hooded · ${Math.round((1 - vals.hooded) * 100)}% Carrion`,
    placeNote: (p) => `${Math.round(p.values.hooded * 100)}% Hooded`,
  },
  {
    key: "rough",
    label: "Roughness",
    title: "How rough European crows sound, place by place",
    ticks: () => ["1.2 dB rougher", "the average", "1.2 dB cleaner"],
    caution: () =>
      "Harmonic contrast in decibels relative to the European average. Carrion and Hooded Crows showed no reliable roughness difference across 1,000 recordists.",
    colour: (vals) => poledColour(vals.rough / 1.2),
    reading: (vals) =>
      Math.abs(vals.rough) < 0.2 ? "about average" : `${Math.abs(vals.rough).toFixed(1)} dB ${vals.rough < 0 ? "rougher" : "cleaner"}`,
    placeNote: (p) =>
      Math.abs(p.values.rough) < 0.2 ? "average" : `${Math.abs(p.values.rough).toFixed(1)} dB ${p.values.rough < 0 ? "rougher" : "cleaner"}`,
  },
];

new RegionMap("Carrion & Hooded Crow", [europeView], EUROPE_LAYERS, {
  figure: document.querySelector("#europe-map-figure"),
  title: document.querySelector("#europe-sky-title"),
  subtitle: document.querySelector("#europe-sky-sub"),
  layers: document.querySelector("#europe-layers"),
  scale: document.querySelector("#europe-scale"),
  caution: document.querySelector("#europe-caution"),
  map: document.querySelector("#europe-map"),
  credit: document.querySelector("#europe-credit"),
  table: document.querySelector("#europe-map-table"),
  toggle: document.querySelector("#europe-map-toggle"),
}).render();

const ravenData = ravenDoc as unknown as { views: RegionView[] };
const RAVEN_LAYERS: RegionLayer[] = [
  {
    key: "pitch",
    label: "Pitch",
    title: "Common Raven pitch, place by place",
    ticks: (v) => [
      `${Math.round(v.averageHz * 2 ** (-1.8 / 12))} Hz or lower`,
      `${v.averageHz} Hz, global average`,
      `${Math.round(v.averageHz * 2 ** (1.8 / 12))} Hz or higher`,
    ],
    caution: (v) =>
      v.key === "na"
        ? "Cepstral spacing over 110–700 Hz (experiment 0629, not yet audited). California/SW ravens average 1.5 semitones lower than Pacific NW & Alaska, while PNW/Alaska and Eastern ravens match."
        : "Shared colour scale with North America. European Common Ravens average 1.9 semitones lower than North American ravens.",
    colour: (vals) => poledColour(vals.pitch / 1.8),
    reading: (vals) => `${vals.hz} Hz (${vals.pitch >= 0 ? "+" : ""}${vals.pitch.toFixed(1)} st)`,
    placeNote: (p) => `${p.values.hz} Hz`,
  },
  {
    key: "duration",
    label: "Call length",
    title: "Common Raven call length, place by place",
    ticks: (v) => [
      `${(v.averageMs ?? 215) - 45} ms or shorter`,
      `${v.averageMs ?? 215} ms, global average`,
      `${(v.averageMs ?? 215) + 45} ms or longer`,
    ],
    caution: (v) =>
      v.key === "na"
        ? "California/SW ravens call about 35 ms shorter than adjacent Pacific NW & Alaska ravens; PNW/Alaska (241 ms) and East/NE (245 ms) are virtually identical."
        : "European Common Ravens average 176 ms against 226 ms across North America (+50 ms gap across 1,490 independent recordists).",
    colour: (vals) => poledColour(vals.dur / 45),
    reading: (vals) => `${vals.ms} ms (${vals.dur >= 0 ? "+" : ""}${Math.round(vals.dur)} ms)`,
    placeNote: (p) => `${p.values.ms} ms`,
  },
  {
    key: "california",
    label: "Model: California clade",
    title: "Where ravens sound like the California clade to a model",
    rising: true,
    views: ["na"],
    ticks: () => ["0%, Holarctic voice", "35%", "70% California clade or more"],
    caution: () =>
      "Out-of-fold BirdNET probability of California/SW vs. Holarctic North America on centered calls (0.772 AUC vs. 0.631 background on Cal/SW vs. PNW/AK; 0.708 vs. 0.600 holding out 5°×5° blocks). Not yet audited.",
    colour: (vals) => (vals.cal === undefined ? null : poledColour(-vals.cal / 0.7)),
    reading: (vals) => (vals.cal === undefined ? "not embedded" : `${Math.round(vals.cal * 100)}% California clade`),
    placeNote: (p) => (p.values.cal === undefined ? "—" : `${Math.round(p.values.cal * 100)}% Cal/SW`),
  },
];

new RegionMap("Common Raven", ravenData.views, RAVEN_LAYERS, {
  figure: document.querySelector("#raven-map-figure"),
  title: document.querySelector("#raven-sky-title"),
  subtitle: document.querySelector("#raven-sky-sub"),
  views: document.querySelector("#raven-views"),
  layers: document.querySelector("#raven-layers"),
  scale: document.querySelector("#raven-scale"),
  caution: document.querySelector("#raven-caution"),
  map: document.querySelector("#raven-map"),
  credit: document.querySelector("#raven-credit"),
  table: document.querySelector("#raven-map-table"),
  toggle: document.querySelector("#raven-map-toggle"),
}).render();
