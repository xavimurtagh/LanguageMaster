export type Heard = "heard" | "stopped" | "broken";

/** Plays one sound at a time, always with the same audio element. An iPhone lets an element make
 * sound only after a tap has started it once, so a new one per sentence would play the first line
 * of a scene and stay silent for the rest. */
class Player {
  private el: HTMLAudioElement | null = null;
  private settle: ((how: Heard) => void) | null = null;

  private element(): HTMLAudioElement {
    return (this.el ??= new Audio());
  }

  /** Resolves when it's over: heard to the end, stopped (or not allowed before the first tap), or unplayable.
   * `rate`: slower or faster than it was recorded, at the same pitch. */
  play(url: string, rate = 1): Promise<Heard> {
    this.stop();
    const el = this.element();
    return new Promise((resolve) => {
      const settle = (how: Heard) => {
        if (this.settle !== settle) return; // something else took over: it was told already
        this.settle = null;
        resolve(how);
      };
      this.settle = settle;
      // Events of the sound before can still arrive, so each asks the element how things are now.
      el.onended = () => el.ended && settle("heard");
      el.onerror = () => el.error && settle("broken");
      el.onpause = () => el.paused && !el.ended && settle("stopped"); // a phone call, headphones pulled out
      el.src = url;
      el.defaultPlaybackRate = el.playbackRate = rate; // a new address goes back to the default
      el.play().catch(() => settle(el.error ? "broken" : "stopped"));
    });
  }

  stop(): void {
    this.settle?.("stopped");
    this.el?.pause();
  }

  /** During a tap: from now on this element may start by itself. */
  unlock(): void {
    if (!this.settle) this.element().load();
  }
}

/** Course sentences, one replacing the other. */
export const voice = new Player();
/** What the server sends while it is still talking (Speak, Kai), played in order. */
export const stream = new Player();

if (typeof document !== "undefined") {
  const unlock = () => [voice, stream].forEach((p) => p.unlock());
  document.addEventListener("click", unlock, { capture: true, once: true });
}
