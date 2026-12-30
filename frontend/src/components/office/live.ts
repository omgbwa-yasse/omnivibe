import { Awareness, applyAwarenessUpdate, encodeAwarenessUpdate, removeAwarenessStates } from "y-protocols/awareness";
import * as Y from "yjs";

import { call, OfficeError } from "./api";
import type { Person } from "./types";

/** How a kind of document lives in Yjs: `build` writes a saved content into an empty doc, `read` does the opposite. */
export type Codec = { build(doc: Y.Doc, content: unknown): void; read(doc: Y.Doc): unknown };

export type Peer = Person & { client: string; color: string };
export type LiveState = {
  ready: boolean;
  status: "saved" | "saving" | "offline";
  peers: Peer[];
  comments: string | null;
  name: string | null;
};

type SyncReply = {
  epoch: number;
  seeded: boolean;
  accepted: boolean;
  seq: number;
  last: number;
  saved: number;
  updates: [number, string][];
  peers: (Person & { client: string; state: string })[];
  comments: string | null;
  name: string;
};

const COLORS = ["#c2410c", "#0f766e", "#7c3aed", "#b91c1c", "#15803d", "#be185d", "#0369a1", "#a16207"];
export const colorOf = (id: number) => COLORS[id % COLORS.length];

const encode = (u: Uint8Array) => {
  let s = "";
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000));
  return btoa(s);
};
const decode = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));

/**
 * Edition of one document by several people. Yjs merges the changes; the server only stores and relays them
 * (plain HTTP: every second with company, less often alone or in a hidden tab). A few seconds after the last change,
 * one editor writes back the readable content, which the server keeps with its versions.
 */
export class Live {
  readonly doc = new Y.Doc();
  readonly awareness = new Awareness(this.doc);
  readonly client = String(this.doc.clientID);
  state: LiveState = { ready: false, status: "saved", peers: [], comments: null, name: null };

  private seq = 0;
  private last = 0;
  private pending: Uint8Array[] = [];
  private dirtySince = 0;
  private dirtyAt = 0;
  private dirtySeq = 0;
  private busy = false;
  private stopped = false;
  private fails = 0;
  private timer: ReturnType<typeof setTimeout> | undefined;
  private listeners = new Set<() => void>();

  constructor(
    private id: number,
    private epoch: number,
    private canEdit: boolean,
    private codec: Codec,
    private onReset: () => void,
  ) {}

  subscribe = (fn: () => void) => {
    this.listeners.add(fn);
    return () => void this.listeners.delete(fn);
  };
  snapshotState = () => this.state;

  private set(patch: Partial<LiveState>) {
    const keys = Object.keys(patch) as (keyof LiveState)[];
    if (keys.every((k) => JSON.stringify(this.state[k]) === JSON.stringify(patch[k]))) return;
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((fn) => fn());
  }

  async start(content: unknown, seeded: boolean, me: Person | null) {
    if (me) this.awareness.setLocalStateField("user", { name: me.name, color: colorOf(me.id) });
    this.doc.on("update", this.changed);
    document.addEventListener("visibilitychange", this.wake);
    window.addEventListener("pagehide", this.leave);
    if (!seeded) {
      if (this.canEdit) {
        const first = new Y.Doc();
        this.codec.build(first, content);
        const state = encode(Y.encodeStateAsUpdate(first));
        first.destroy();
        while (!this.stopped) {
          try {
            await call("POST", `doc/${this.id}/seed`, { epoch: this.epoch, client: this.client, state });
            break;
          } catch (e) {
            if (e instanceof OfficeError && e.status && e.status < 500) break;
            this.set({ status: "offline" });
            await new Promise((r) => setTimeout(r, 3000));
          }
        }
      } else {
        // A reader does not open the live edition: the saved content is shown until an editor arrives.
        this.codec.build(this.doc, content);
        this.set({ ready: true });
      }
    }
    if (!this.stopped) void this.tick();
  }

  private changed = (u: Uint8Array, origin: unknown) => {
    if (origin === this || !this.canEdit || this.stopped) return;
    this.pending.push(u);
    this.dirtyAt = Date.now();
    this.dirtySince ||= this.dirtyAt;
    this.set({ status: this.state.status === "offline" ? "offline" : "saving" });
    this.plan(250);
  };

  private wake = () => {
    if (!document.hidden) this.plan(0);
  };

  private plan(ms: number) {
    if (this.stopped || this.busy) return;
    clearTimeout(this.timer);
    this.timer = setTimeout(() => void this.tick(), ms);
  }

  private presence() {
    return this.awareness.getLocalState() ? encode(encodeAwarenessUpdate(this.awareness, [this.doc.clientID])) : "";
  }

  private async tick() {
    if (this.busy || this.stopped) return;
    this.busy = true;
    const mine = this.pending;
    this.pending = [];
    try {
      const updates = mine.length ? [encode(Y.mergeUpdates(mine))] : [];
      const r = await call<SyncReply>("POST", `doc/${this.id}/sync`, {
        epoch: this.epoch,
        client: this.client,
        since: this.seq,
        updates,
        presence: this.presence(),
      });
      if (this.stopped) return;
      this.fails = 0;
      if (r.epoch !== this.epoch || !r.accepted || (r.seeded && !this.canEdit && this.seq === 0 && this.state.ready)) {
        this.stop();
        this.onReset();
        return;
      }
      if (r.updates.length) {
        Y.transact(this.doc, () => r.updates.forEach(([, u]) => Y.applyUpdate(this.doc, decode(u), this)), this);
      }
      this.seq = r.seq;
      this.last = r.last;
      if (mine.length) this.dirtySeq = r.last;
      if (this.dirtySince && !this.pending.length && r.saved >= this.dirtySeq) this.dirtySince = 0;
      this.meet(r.peers);
      this.set({
        ready: this.state.ready || r.seeded,
        comments: r.comments,
        name: r.name,
        status: this.dirtySince ? "saving" : "saved",
      });
      await this.save();
    } catch (e) {
      this.pending = [...mine, ...this.pending];
      this.fails += 1;
      if (e instanceof OfficeError && [401, 403, 404, 422].includes(e.status)) {
        // The right was taken back, or the document is in the trash: reload to show it.
        this.stop();
        this.onReset();
        return;
      }
      this.set({ status: "offline" });
    } finally {
      this.busy = false;
      const calm = document.hidden ? 15000 : this.state.peers.length ? 1000 : 4000;
      const next = this.fails
        ? Math.min(1500 * 2 ** this.fails, 20000)
        : this.pending.length || this.seq < this.last
          ? 250
          : this.dirtySince
            ? Math.min(calm, 1500)
            : calm;
      this.plan(next);
    }
  }

  /** Write back the readable content once the typing pauses (3 s), or every 20 s while it lasts. */
  private async save(force = false) {
    const now = Date.now();
    if (!this.dirtySince || this.pending.length || this.seq < this.last) return;
    if (!force && now - this.dirtyAt < 3000 && now - this.dirtySince < 20000) return;
    const upto = this.seq;
    const r = await call<{ saved: boolean }>("POST", `doc/${this.id}/snapshot`, {
      epoch: this.epoch,
      upto,
      content: this.codec.read(this.doc),
      state: encode(Y.encodeStateAsUpdate(this.doc)),
    });
    if (r.saved && !this.pending.length) {
      this.dirtySince = 0;
      this.set({ status: "saved" });
    }
  }

  /** Ends when everything typed is written (before a named version, an export or a suggestion). */
  async flush() {
    for (let i = 0; i < 40 && (this.dirtySince || this.pending.length) && !this.stopped; i++) {
      if (!this.busy) {
        this.dirtyAt = 0;
        clearTimeout(this.timer);
        await this.tick();
      }
      if (this.fails) return;
      await new Promise((r) => setTimeout(r, 120));
    }
  }

  private meet(peers: SyncReply["peers"]) {
    const here = new Set(peers.map((p) => Number(p.client)));
    for (const p of peers) {
      if (!p.state) continue;
      try {
        applyAwarenessUpdate(this.awareness, decode(p.state), this);
      } catch {
        /* an unreadable cursor is simply not shown */
      }
    }
    const gone = [...this.awareness.getStates().keys()].filter((c) => c !== this.doc.clientID && !here.has(c));
    if (gone.length) removeAwarenessStates(this.awareness, gone, this);
    this.set({
      peers: peers.map((p) => ({
        id: p.id,
        name: p.name,
        username: p.username,
        client: p.client,
        color: colorOf(p.id),
      })),
    });
  }

  private leave = () => {
    if (this.stopped) return;
    const updates = this.pending.length ? [encode(Y.mergeUpdates(this.pending))] : [];
    this.pending = [];
    const body = { epoch: this.epoch, client: this.client, since: this.seq, updates, leave: true };
    void call("POST", `doc/${this.id}/sync`, body, { keepalive: true }).catch(() => undefined);
  };

  private stop() {
    this.stopped = true;
    clearTimeout(this.timer);
    this.doc.off("update", this.changed);
    document.removeEventListener("visibilitychange", this.wake);
    window.removeEventListener("pagehide", this.leave);
  }

  destroy() {
    this.leave();
    this.stop();
    this.awareness.destroy();
    this.doc.destroy();
  }
}
