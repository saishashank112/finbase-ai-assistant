import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { MessageBubble } from "../src/components/chat/MessageBubble";
import { KnowledgeBasePage } from "../src/pages/KnowledgeBasePage";
import type { MessageRecord } from "../src/types/api";

vi.mock("../src/services/apiService", () => ({
  apiService: {
    getKbStatus: vi.fn().mockResolvedValue({
      ready: true,
      collection_name: "finbase_knowledge_base",
      embedding_model: "BAAI/bge-small-en-v1.5",
      embedding_dimension: 384,
      chunk_strategy_version: "structure-v1",
      chunk_size_tokens: 600,
      chunk_overlap_tokens: 90,
      documents_count: 6,
      total_pages: 152,
      indexed_canonical_chunks: 130,
      total_extracted_units: 700,
      duplicate_units_detected: 570,
      duplicate_clusters_count: 66,
      flagged_anomalies_count: 10,
      last_ingested_at: "2026-12-25T12:00:00Z",
    }),
    listDocuments: vi.fn().mockResolvedValue([
      {
        filename: "sample_5.pdf",
        document_title: "FinBase Personal Loans Master Policy",
        document_code: "FB-POL-PL-2026-V4",
        effective_date: "October 1, 2026",
        issuing_authority: "FinBase Credit",
        classification: "Official",
        page_count: 26,
        document_category: "Personal Loans",
        sha256: "abc",
        processing_status: "processed",
        raw_sections_count: 120,
        canonical_chunks_count: 24,
        duplicate_chunks_count: 96,
        tables_extracted: 16,
        missing_toc_sections: [],
        anomaly_count: 4,
        currency_glyph_replacements: 55,
      },
    ]),
    getQualityReport: vi.fn().mockResolvedValue({
      generated_at: "2026-12-25T12:00:00Z",
      currency_normalization_summary: { "sample_5.pdf": 55 },
      duplicate_summary: {},
      anomalies: [
        {
          code: "MALFORMED_CURRENCY_VALUE",
          severity: "high",
          source_filename: "sample_5.pdf",
          document_code: "FB-POL-PL-2026-V4",
          section_number: "21",
          page_number: 9,
          description: "Source contains malformed figure '1,00,0'.",
        },
      ],
      missing_toc_sections: {},
    }),
    getDocumentUrl: vi.fn((filename: string, inline = false) => `/api/v1/knowledge-base/documents/${filename}/download?inline=${inline}`),
  },
}));

describe("MessageBubble & Citations", () => {
  it("renders grounded badge, citation button, and triggers callbacks", () => {
    const onSelectCitation = vi.fn();
    const onFeedback = vi.fn();
    const msg: MessageRecord = {
      message_id: "m1",
      conversation_id: "c1",
      role: "assistant",
      content: "Foreclosure charge is **3%** before 24 months [C1].",
      citations: [
        {
          citation_id: "C1",
          chunk_id: "FB-POL-PL__S6.2__P3",
          source_filename: "sample_5.pdf",
          document_title: "FinBase Personal Loans",
          document_code: "FB-POL-PL-2026-V4",
          document_category: "Personal Loans",
          section_number: "6.2",
          section_title: "Foreclosure Charges",
          page_number: 3,
          excerpt: "The foreclosure charge is 3%.",
          relevance_score: 0.92,
          retrieval_method: "hybrid",
          content_role: "core_policy",
          data_quality_flags: ["GST_OMISSION_CONFLICT"],
        },
      ],
      abstained: false,
      ambiguity_flagged: true,
      follow_up_suggestions: ["What about after 24 months?"],
      created_at: new Date().toISOString(),
    };

    render(
      <MessageBubble message={msg} onSelectCitation={onSelectCitation} onFeedback={onFeedback} />,
    );
    expect(screen.getByText(/Grounded in FinBase Docs/i)).toBeInTheDocument();
    expect(screen.getByText(/Source Conflict \/ Ambiguity Flagged/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /C1/i }));
    expect(onSelectCitation).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: /^Helpful answer$/i }));
    expect(onFeedback).toHaveBeenCalledWith("m1", "up");
  });
});

describe("KnowledgeBasePage", () => {
  it("renders document inventory and flagged anomalies", async () => {
    render(
      <MemoryRouter>
        <KnowledgeBasePage />
      </MemoryRouter>,
    );
    expect(await screen.findByText(/FinBase Personal Loans Master Policy/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Data Quality Audit/i }));
    expect(await screen.findByText(/MALFORMED_CURRENCY_VALUE/i)).toBeInTheDocument();
  });
});
