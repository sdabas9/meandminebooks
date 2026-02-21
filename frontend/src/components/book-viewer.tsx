"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { BookPage } from "@/types";

interface BookViewerProps {
  pages: BookPage[];
  kidName: string;
  pdfUrl: string | null;
}

export function BookViewer({ pages, kidName, pdfUrl }: BookViewerProps) {
  const [currentPage, setCurrentPage] = useState(0);
  const page = pages[currentPage];

  return (
    <div className="space-y-6">
      <div className="overflow-hidden rounded-xl border bg-white shadow-lg">
        {page?.image_url && (
          <img
            src={page.image_url}
            alt={`Page ${page.page_number}`}
            className="h-96 w-full object-cover"
          />
        )}
        <div className="p-8">
          <p className="text-center text-xl leading-relaxed">{page?.story_text}</p>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <Button
          variant="outline"
          onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
          disabled={currentPage === 0}
        >
          Previous
        </Button>
        <span className="text-sm text-muted-foreground">
          Page {currentPage + 1} of {pages.length}
        </span>
        <Button
          variant="outline"
          onClick={() => setCurrentPage((p) => Math.min(pages.length - 1, p + 1))}
          disabled={currentPage === pages.length - 1}
        >
          Next
        </Button>
      </div>

      {pdfUrl && (
        <div className="text-center">
          <a href={pdfUrl} target="_blank" rel="noopener noreferrer">
            <Button>Download PDF</Button>
          </a>
        </div>
      )}
    </div>
  );
}
