import { useEffect, useRef } from "react";
import { AlertTriangle, BookOpen, FileText, X } from "lucide-react";
import type { Citation } from "../../types/api";
import { Badge } from "../common/UiPrimitives";

interface CitationDrawerProps {
  citation: Citation | null;
  onClose: () => void;
}

export function CitationDrawer({ citation, onClose }: CitationDrawerProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (citation && !dialog.open) {
      dialog.showModal();
    } else if (!citation && dialog.open) {
      dialog.close();
    }
  }, [citation]);

  // Pointer-based light-dismiss fallback for browsers without native closedby="any"
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    let pressedOutside = false;
    const isOutside = (e: PointerEvent) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    const onDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) dialog.close();
    };
    const onCloseEvt = () => {
      dialog.returnValue = "";
      onClose();
    };
    dialog.addEventListener("pointerdown", onDown);
    dialog.addEventListener("pointerup", onUp);
    dialog.addEventListener("close", onCloseEvt);
    return () => {
      dialog.removeEventListener("pointerdown", onDown);
      dialog.removeEventListener("pointerup", onUp);
      dialog.removeEventListener("close", onCloseEvt);
    };
  }, [onClose]);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="citation-drawer-title"
      className="citation-dialog"
      {...({ closedby: "any" } as Record<string, string>)}
    >
      {citation && (
        <div className="flex h-full flex-col bg-white shadow-2xl border-l border-slate-200">
          <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <Badge tone="blue">{citation.citation_id}</Badge>
                <Badge tone="neutral">{citation.document_category}</Badge>
              </div>
              <h1
                id="citation-drawer-title"
                className="text-base font-semibold text-slate-900 leading-snug"
              >
                {citation.document_title}
              </h1>
              <p className="mt-0.5 text-xs text-slate-500">
                {citation.document_code} &middot; {citation.source_filename}
              </p>
            </div>
            <button
              type="button"
              onClick={() => dialogRef.current?.close()}
              aria-label="Close source reference"
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 transition-colors"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Section</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900">
                  Section {citation.section_number}
                </p>
                <p className="mt-0.5 text-xs text-slate-600 line-clamp-2">
                  {citation.section_title}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-medium text-slate-500">Location &amp; Retrieval</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900">
                  Page {citation.page_number}
                  {citation.page_end && citation.page_end > citation.page_number
                    ? `–${citation.page_end}`
                    : ""}
                </p>
                <p className="mt-0.5 text-xs text-slate-600">
                  Relevance {(citation.relevance_score * 100).toFixed(0)}% &middot;{" "}
                  {citation.retrieval_method}
                </p>
              </div>
            </div>

            {citation.data_quality_flags.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
                <div className="flex items-center gap-1.5 font-semibold mb-1">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                  Source Quality Notice
                </div>
                <p className="text-amber-800">
                  This passage carries data-quality flags detected during ingestion:{" "}
                  <span className="font-mono">{citation.data_quality_flags.join(", ")}</span>.
                  Review the Knowledge Base audit report for details.
                </p>
              </div>
            )}

            <div>
              <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-700">
                <BookOpen className="h-3.5 w-3.5 text-blue-600" />
                Supporting Excerpt
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-6 text-slate-800 whitespace-pre-wrap">
                {citation.excerpt}
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-[11px] text-slate-500">
              <FileText className="h-3.5 w-3.5 text-slate-400 shrink-0" />
              <span className="truncate font-mono">{citation.chunk_id}</span>
            </div>
          </div>
        </div>
      )}
    </dialog>
  );
}
