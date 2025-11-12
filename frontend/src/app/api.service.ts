import { HttpClient, HttpHeaders } from "@angular/common/http";
import { Injectable } from "@angular/core";
import { Observable } from "rxjs";

import { DeviceKeyService } from "./device-key.service";

export interface ListDTO {
  id: string;
  name: string;
  kind: "normal" | "prioritized" | "sensitive";
  color: string;
  created_at: string;
  updated_at: string;
}

export interface TaskDTO {
  id: string;
  list_id: string;
  title: string;
  description: string | null;
  order_index: number;
  is_completed: boolean;
  activated_at: string;
  completed_at: string | null;
  is_sensitive: boolean;
  priority: "none" | "low" | "medium" | "high";
  created_at: string;
  updated_at: string;
}

@Injectable({ providedIn: "root" })
export class ApiService {
  private readonly baseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8000";

  constructor(private readonly http: HttpClient, private readonly deviceKey: DeviceKeyService) {}

  private headers(): HttpHeaders {
    return new HttpHeaders({ "X-Device-Key": this.deviceKey.getKey() });
  }

  lists(): Observable<ListDTO[]> {
    return this.http.get<ListDTO[]>(`${this.baseUrl}/api/lists/`, { headers: this.headers() });
  }

  createList(payload: Pick<ListDTO, "name" | "kind" | "color">): Observable<ListDTO> {
    return this.http.post<ListDTO>(`${this.baseUrl}/api/lists/`, payload, { headers: this.headers() });
  }

  updateList(id: string, payload: Partial<ListDTO>): Observable<ListDTO> {
    return this.http.patch<ListDTO>(`${this.baseUrl}/api/lists/${id}/`, payload, { headers: this.headers() });
  }

  deleteList(id: string): Observable<void> {
    return this.http.delete<void>(`${this.baseUrl}/api/lists/${id}/`, { headers: this.headers() });
  }

  tasks(listId: string, completed: "true" | "false" | "all" = "false"): Observable<TaskDTO[]> {
    const search = new URLSearchParams({ completed });
    return this.http.get<TaskDTO[]>(`${this.baseUrl}/api/lists/${listId}/tasks?${search}`, { headers: this.headers() });
  }

  createTask(listId: string, payload: { title: string; description?: string; priority?: TaskDTO["priority"] }): Observable<TaskDTO> {
    return this.http.post<TaskDTO>(`${this.baseUrl}/api/lists/${listId}/tasks`, payload, { headers: this.headers() });
  }

  completeTask(taskId: string): Observable<TaskDTO> {
    return this.http.patch<TaskDTO>(`${this.baseUrl}/api/tasks/${taskId}/complete`, { completed: true }, { headers: this.headers() });
  }

  reorderTasks(listId: string, orderedIds: string[]): Observable<void> {
    return this.http.patch<void>(`${this.baseUrl}/api/lists/${listId}/tasks/reorder`, { orderedIds }, { headers: this.headers() });
  }

  settings(payload: { reminder_opt_in: boolean; include_sensitive_in_emails: boolean; email?: string }): Observable<void> {
    return this.http.patch<void>(`${this.baseUrl}/api/me/settings`, payload, { headers: this.headers() });
  }
}
