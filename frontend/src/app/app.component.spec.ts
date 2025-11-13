import { render } from "@testing-library/angular";
import { fireEvent, screen } from "@testing-library/dom";
import { of } from "rxjs";
import { describe, expect, vi, it } from "vitest";

import { ApiService } from "./api.service";
import { AppComponent } from "./app.component";
import { SoundService } from "./sound.service";
class ApiServiceStub {
  lists = vi.fn(() => of([]));

  createList = vi.fn(() =>
    of({
      id: "1",
      name: "Today",
      kind: "normal",
      color: "#fff",
      created_at: "",
      updated_at: "",
    }),
  );

  tasks = vi.fn(() => of([]));
  createTask = vi.fn(() => of());
  completeTask = vi.fn(() => of());
  reorderTasks = vi.fn(() => of());
}

class SoundServiceStub {
  playCompletion = vi.fn(() => Promise.resolve());
}

describe("AppComponent", () => {
  it("renders empty state", async () => {
    await render(AppComponent, {
      providers: [
        { provide: ApiService, useClass: ApiServiceStub },
        { provide: SoundService, useClass: SoundServiceStub },
      ],
    });

    expect(screen.getByText(/Create a list/)).toBeVisible();
  });

  it("submits new list", async () => {
    const api = new ApiServiceStub();
    await render(AppComponent, {
      providers: [
        { provide: ApiService, useValue: api },
        { provide: SoundService, useClass: SoundServiceStub },
      ],
    });

    const input = screen.getByPlaceholderText("New list") as HTMLInputElement;
    input.value = "Focus";
    fireEvent.input(input);

    const form = input.closest("form");
    if (!form) {
      throw new Error("form element not found");
    }
    fireEvent.submit(form);

    expect(api.createList).toHaveBeenCalled();
  });
});
