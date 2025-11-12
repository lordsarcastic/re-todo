# Frontend (Angular + Vite)

## Stack Summary
- **Framework:** Angular 19 standalone components
- **Bundler/Dev server:** Vite 5 with `@analogjs/vite-plugin-angular`
- **Styling:** Tailwind CSS 3
- **DnD:** Angular CDK DragDrop
- **Testing:** Vitest + Testing Library + happy-dom
- **Lint/Format:** Biome

## Project Layout
```
frontend/
├─ src/
│  ├─ main.ts               # Bootstraps AppComponent
│  ├─ styles.css            # Tailwind entry
│  └─ app/
│     ├─ app.component.ts   # Primary UI + state orchestration
│     ├─ app.component.html
│     ├─ app.component.spec.ts
│     ├─ api.service.ts     # Typed REST client w/ device-key header
│     ├─ device-key.service.ts
│     └─ sound.service.ts   # Ta-da sound generator
├─ package.json
├─ tsconfig*.json
├─ tailwind.config.ts
├─ vite.config.ts
└─ biome.json
```

## UI Responsibilities
- List picker with prioritized/sensitive labels.
- Task column supporting drag-and-drop reordering via CDK.
- Inline forms for creating lists and tasks.
- Completion button (“Ta-da”) triggers backend call then plays audio through `SoundService`.
- Device key stored in `localStorage` to maintain anonymous sessions across reloads.

## Running Locally
1. **Install deps**
   ```bash
   cd frontend
   npm install
   ```
2. **Dev server**
   ```bash
   npm run dev -- --host
   ```
   Access via http://localhost:5173 (proxying API requests to `VITE_API_BASE_URL`, default 8000).
3. **Environment config**
   - Create `.env` or `.env.local` with `VITE_API_BASE_URL=http://localhost:8000` if using a non-default port.

## Testing & Quality
- **Unit tests:** `npm run test -- --run`
- **Lint/format:** `npm run lint` (Biome) or `npx @biomejs/biome check .`
- Vitest configuration (`vite.config.ts`) enables happy-dom and coverage reporters for CI.

## Building for Production
```bash
npm run build
```
Outputs static assets to `dist/`. The Dockerfile builds once and serves via nginx (port 80 in container). During Docker Compose runs, that container is mapped to host port 5173.

## Extending the UI
- Add new services under `src/app/` and provide them via Angular’s DI.
- Keep API contracts centralized in `api.service.ts` to ensure DTO typing matches the backend.
- Tailwind utility classes keep layout simple; add shared styles via component-level `.css` files when needed.

Head to the [operations guide](operations.md) for Docker, Makefile, and CI usage.
