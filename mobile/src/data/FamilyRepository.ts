import type { FamilyRecord } from "../domain/families";

export interface FamilyRepository {
  add(family: Omit<FamilyRecord, "serverId" | "syncedAt">): Promise<FamilyRecord>;
  get(uuid: string): Promise<FamilyRecord | null>;
  list(): Promise<FamilyRecord[]>;
  update(uuid: string, patch: Partial<FamilyRecord>): Promise<FamilyRecord>;
  /** Families the server has not seen yet — pushed before any capture referencing them. */
  pendingSync(): Promise<FamilyRecord[]>;
  /** Drop server IDs and sync timestamps when switching to a different field server. */
  forgetServerState(): Promise<void>;
  remove(uuid: string): Promise<void>;
}
