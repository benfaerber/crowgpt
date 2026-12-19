/**
 * The Findings page's own script: the board of findings and the figure of a
 * run of caws. Neither is on any other page, so they load here and not in
 * main.ts.
 */

import { FindingBoard } from "./finding-board";
import { RunFigure } from "./run-figure";

new FindingBoard({
  figure: document.querySelector("#finding-board"),
  sky: document.querySelector("#finding-sky"),
  kinds: document.querySelector("#finding-kinds"),
  hint: document.querySelector("#finding-hint"),
  crow: document.querySelector("#finding-crow"),
}).render();

new RunFigure({
  tracks: document.querySelector("#finding-run-tracks"),
  audio: document.querySelector("#finding-run-audio"),
  table: document.querySelector("#finding-run-table"),
  toggle: document.querySelector("#finding-run-toggle"),
}).render();
