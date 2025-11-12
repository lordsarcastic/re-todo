import { Injectable, signal } from "@angular/core";

const STORAGE_KEY = "retodo-device-key";

@Injectable({ providedIn: "root" })
export class DeviceKeyService {
  private readonly value = signal(this.ensureKey());

  getKey(): string {
    return this.value();
  }

  private ensureKey(): string {
    const existing =
      typeof window !== "undefined"
        ? window.localStorage.getItem(STORAGE_KEY)
        : null;
    if (existing) {
      return existing;
    }
    const generated = this.generateUuid();
    if (typeof window !== "undefined") {
      window.localStorage.setItem(STORAGE_KEY, generated);
    }
    return generated;
  }

  private generateUuid(): string {
    if (globalThis.crypto?.randomUUID) {
      return globalThis.crypto.randomUUID();
    }
    const template = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx";
    return template.replace(/[xy]/g, (char) => {
      const rnd = (Math.random() * 16) | 0;
      const value = char === "x" ? rnd : (rnd & 0x3) | 0x8;
      return value.toString(16);
    });
  }
}
