/** Plays audio chunks strictly in arrival order; the backend streams one wav per
 * sentence, so overlapping playback would garble the buddy's reply. */
export class AudioQueue {
  private queue: string[] = [];
  private playing = false;

  enqueue(buf: ArrayBuffer): void {
    const url = URL.createObjectURL(new Blob([buf], { type: "audio/wav" }));
    this.queue.push(url);
    this.playNext();
  }

  clear(): void {
    this.queue.forEach((url) => URL.revokeObjectURL(url));
    this.queue = [];
  }

  private playNext(): void {
    if (this.playing) return;
    const url = this.queue.shift();
    if (!url) return;
    this.playing = true;
    const audio = new Audio(url);
    const done = () => {
      URL.revokeObjectURL(url);
      this.playing = false;
      this.playNext();
    };
    audio.onended = done;
    audio.onerror = done;
    audio.play().catch(done);
  }
}
