import { Suspense } from "react";
import { WorkspaceClient } from "./workspace-client";

function WorkspaceFallback() {
  return (
    <main className="min-h-screen bg-[#f5f6f3] text-[#1c241f]">
      <aside className="fixed left-0 top-0 hidden h-screen w-60 border-r border-[#dde1da] bg-white md:block">
        <div className="flex h-16 items-center gap-3 border-b border-[#e7e9e4] px-5">
          <span className="grid size-8 place-items-center rounded-md bg-[#17231d] text-[#d6f36a]">
            J
          </span>
          <span className="font-semibold">Jurisoft</span>
        </div>
      </aside>
      <section className="md:ml-60">
        <header className="flex h-16 items-center border-b border-[#dde1da] bg-white px-5 lg:px-8">
          <div>
            <p className="text-xs text-muted-foreground">Contrato</p>
            <div className="mt-1 h-4 w-44 animate-pulse rounded bg-[#e7e9e4]" />
          </div>
        </header>
        <div className="grid gap-4 p-5 lg:p-8 xl:grid-cols-[minmax(0,1.45fr)_380px]">
          <div className="min-h-140 animate-pulse rounded-lg border border-border bg-white" />
          <aside className="space-y-4">
            <div className="h-36 animate-pulse rounded-lg border border-border bg-white" />
            <div className="h-28 animate-pulse rounded-lg border border-border bg-white" />
          </aside>
        </div>
      </section>
    </main>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<WorkspaceFallback />}>
      <WorkspaceClient />
    </Suspense>
  );
}
