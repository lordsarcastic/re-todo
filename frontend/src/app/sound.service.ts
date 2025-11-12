import { Injectable } from "@angular/core";

@Injectable({ providedIn: "root" })
export class SoundService {
  async playCompletion(): Promise<void> {
    if (typeof window === "undefined" || !(window as Window).AudioContext) {
      return;
    }
    const context = new AudioContext();
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.type = "triangle";
    oscillator.frequency.value = 880;
    gain.gain.value = 0.2;
    oscillator.connect(gain);
    gain.connect(context.destination);
    oscillator.start();
    oscillator.stop(context.currentTime + 0.4);
    await new Promise<void>((resolve) => {
      oscillator.addEventListener("ended", () => resolve(), { once: true });
    });
    context.close();
  }
}
