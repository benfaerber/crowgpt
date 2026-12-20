import { useEffect, useRef } from "react";

import type { QuickTileAction } from "../domain/settings";
import type { PocketTileRequest } from "../recording/Recorder";
import type { AppServices } from "./AppServices";
import { log } from "./Log";

export type PocketControl = Record<PocketTileRequest, () => Promise<void>>;

/**
 * Acts on taps of the Quick Settings tile, and tells it which of its two jobs
 * it has.
 *
 * Asked for at mount as well as on the event, because the tap may be what
 * launched the app.
 */
export function usePocketTile(
  services: AppServices,
  mode: QuickTileAction,
  control: PocketControl,
): void {
  const latest = useRef(control);
  latest.current = control;

  useEffect(() => {
    services.recorder.setPocketTileMode?.(mode);
  }, [mode, services]);

  useEffect(() => {
    const { recorder } = services;
    const answer = () => {
      const request = recorder.takePocketTileRequest?.();
      if (!request) return;
      log.info("recorder", "pocket tile tapped", { request });
      void latest.current[request]().catch((failure) =>
        log.error("recorder", "pocket tile failed", failure, { request }));
    };
    const unsubscribe = recorder.onPocketTile?.(answer);
    answer();
    return unsubscribe;
  }, [services]);
}
