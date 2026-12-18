/**
 * The Accents page's own script. The map's hexagons and coastlines are bundled
 * data, so they load here and not in main.ts, which every page shares.
 */

import { AccentMap } from "./accent-map";
import { PlaceRanges } from "./accent-ranges";

new AccentMap({
  figure: document.querySelector("#accent-map-figure"),
  sky: document.querySelector("#accent-sky"),
  title: document.querySelector("#accent-sky-title"),
  layers: document.querySelector("#accent-layers"),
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
