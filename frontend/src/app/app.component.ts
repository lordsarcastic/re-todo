import { CommonModule } from "@angular/common";
import { Component, computed, signal } from "@angular/core";
import { FormsModule } from "@angular/forms";
import {
  CdkDragDrop,
  DragDropModule,
  moveItemInArray,
} from "@angular/cdk/drag-drop";
import { firstValueFrom } from "rxjs";

import { ApiService, ListDTO, TaskDTO } from "./api.service";
import { SoundService } from "./sound.service";

@Component({
  selector: "app-root",
  standalone: true,
  imports: [CommonModule, FormsModule, DragDropModule],
  templateUrl: "./app.component.html",
  styleUrls: ["./app.component.css"],
})
export class AppComponent {
  readonly lists = signal<ListDTO[]>([]);
  readonly activeListId = signal<string | null>(null);
  readonly taskMap = signal<Record<string, TaskDTO[]>>({});
  newListName = "";
  newTaskTitle = "";

  readonly activeList = computed(
    () => this.lists().find((list) => list.id === this.activeListId()) ?? null,
  );

  constructor(
    private readonly api: ApiService,
    private readonly sound: SoundService,
  ) {
    void this.bootstrap();
  }

  tasksFor(listId: string): TaskDTO[] {
    return this.taskMap()[listId] ?? [];
  }

  trackTask(_index: number, task: TaskDTO): string {
    return task.id;
  }

  private async bootstrap(): Promise<void> {
    const lists = await firstValueFrom(this.api.lists());
    this.lists.set(lists);
    if (lists.length) {
      this.activeListId.set(lists[0].id);
      await this.loadTasks(lists[0].id);
    }
  }

  async refreshLists(): Promise<void> {
    const lists = await firstValueFrom(this.api.lists());
    this.lists.set(lists);
    if (!lists.find((list) => list.id === this.activeListId())) {
      this.activeListId.set(lists[0]?.id ?? null);
    }
    if (this.activeListId()) {
      await this.loadTasks(this.activeListId()!);
    }
  }

  async selectList(id: string): Promise<void> {
    this.activeListId.set(id);
    await this.loadTasks(id);
  }

  async createList(): Promise<void> {
    if (!this.newListName.trim()) {
      return;
    }
    const payload = {
      name: this.newListName.trim(),
      kind: "normal" as const,
      color: "#4F46E5",
    };
    const created = await firstValueFrom(this.api.createList(payload));
    this.newListName = "";
    await this.refreshLists();
    this.activeListId.set(created.id);
  }

  async createTask(): Promise<void> {
    const activeList = this.activeList();
    if (!activeList || !this.newTaskTitle.trim()) {
      return;
    }
    await firstValueFrom(
      this.api.createTask(activeList.id, { title: this.newTaskTitle.trim() }),
    );
    this.newTaskTitle = "";
    await this.loadTasks(activeList.id);
  }

  async completeTask(task: TaskDTO): Promise<void> {
    await firstValueFrom(this.api.completeTask(task.id));
    await this.sound.playCompletion();
    if (this.activeListId()) {
      await this.loadTasks(this.activeListId()!);
    }
  }

  async dropTask(event: CdkDragDrop<TaskDTO[]>, listId: string): Promise<void> {
    if (event.previousIndex === event.currentIndex) {
      return;
    }
    const clone = [...this.tasksFor(listId)];
    moveItemInArray(clone, event.previousIndex, event.currentIndex);
    this.taskMap.update((current) => ({ ...current, [listId]: clone }));
    await firstValueFrom(
      this.api.reorderTasks(
        listId,
        clone.map((task) => task.id),
      ),
    );
  }

  private async loadTasks(listId: string): Promise<void> {
    const tasks = await firstValueFrom(this.api.tasks(listId, "false"));
    this.taskMap.update((current) => ({ ...current, [listId]: tasks }));
  }
}
