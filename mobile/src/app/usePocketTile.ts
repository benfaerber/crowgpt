import { useEffect, useRef } from "react";

import type { AppServices } from "./AppServices";
import { log } from "./Log";

export interface PocketControl {
  record: () => Promise<void>;
  stop: () => Promise<void>;
}

/**
 * Acts on taps of the Quick Settings tile.
 *
 * Asked for at mount as well as on the event, because the tap may be what
 * launched the app.
 */
export function usePocketTile(services: AppServices, control: PocketControl): void {
  const latest = useRef(control);
  latest.current = control;

  useEffect(() => {
    const { recorder } = services;
    const answer = () => {
      const request = recorder.takePocketTileRequest?.();
      if (!request) return;
      log.info("recorder", "pocket tile tapped", { request });
      const act = request === "record" ? latest.current.record : latest.current.stop;
      void act().catch((failure) => log.error("recorder", "pocket tile failed", failure, { request }));
    };
    const unsubscribe = recorder.onPocketTile?.(answer);
    answer();
    return unsubscribe;
  }, [services]);
}
