"use client";

import { ChevronLeft, ChevronRight, LoaderCircle } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { GlobalWorkerOptions, getDocument } from "pdfjs-dist";

GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url,
).toString();

export function PdfViewer({ blob }: { blob: Blob }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pageNumber, setPageNumber] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function render() {
      setLoading(true);
      const document = await getDocument({ data: new Uint8Array(await blob.arrayBuffer()) }).promise;
      if (cancelled) return;
      setPageCount(document.numPages);
      const page = await document.getPage(pageNumber);
      const canvas = canvasRef.current;
      if (!canvas) return;
      const context = canvas.getContext("2d");
      if (!context) return;

      const baseViewport = page.getViewport({ scale: 1 });
      const scale = Math.min(1.25, 760 / baseViewport.width);
      const viewport = page.getViewport({ scale });
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      await page.render({ canvas, canvasContext: context, viewport }).promise;
      if (!cancelled) setLoading(false);
    }

    render().catch(() => setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [blob, pageNumber]);

  return (
    <div className="flex min-h-140 flex-col overflow-hidden rounded-lg border border-border bg-[#e9e7e2]">
      <div className="flex h-12 items-center justify-between border-b border-border bg-white px-3">
        <span className="text-xs font-medium text-muted-foreground">Documento original</span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            className="grid size-8 place-items-center rounded-md border border-border disabled:opacity-40"
            disabled={pageNumber <= 1}
            onClick={() => setPageNumber((current) => current - 1)}
            aria-label="Página anterior"
          >
            <ChevronLeft size={16} />
          </button>
          <span className="min-w-16 text-center text-xs">{pageNumber} / {pageCount}</span>
          <button
            type="button"
            className="grid size-8 place-items-center rounded-md border border-border disabled:opacity-40"
            disabled={pageNumber >= pageCount}
            onClick={() => setPageNumber((current) => current + 1)}
            aria-label="Próxima página"
          >
            <ChevronRight size={16} />
          </button>
        </div>
      </div>
      <div className="relative flex flex-1 items-start justify-center overflow-auto p-5">
        {loading && (
          <LoaderCircle className="absolute left-1/2 top-10 animate-spin text-muted-foreground" />
        )}
        <canvas ref={canvasRef} className="max-w-full bg-white shadow-lg" />
      </div>
    </div>
  );
}
