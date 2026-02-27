"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

interface BookPage {
  id: string;
  page_number: number;
  story_text: string;
  image_prompt: string | null;
  image_url: string | null;
}

interface ModelLog {
  step: string;
  model: string;
  input: string;
  output: string;
}

interface Book {
  id: string;
  kid_name: string;
  kid_age: number;
  theme: string;
  status: string;
  pdf_url: string | null;
  pipeline_state: {
    model_logs?: ModelLog[];
    [key: string]: unknown;
  } | null;
  created_at: string;
  user_email: string;
  pages: BookPage[];
}

const STATUS_COLORS: Record<string, string> = {
  completed: "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400",
  generating: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400",
  failed: "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400",
  pending: "bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-400",
};

function StatusBadge({ status }: { status: string }) {
  const colorClass =
    STATUS_COLORS[status] ?? STATUS_COLORS.pending;
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${colorClass}`}
    >
      {status}
    </span>
  );
}

export default function BookDetailPage() {
  const params = useParams();
  const bookId = params.id as string;

  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchBook() {
      try {
        const resp = await api.get<Book>(`/admin/books/${bookId}`);
        setBook(resp.data);
      } catch (err: unknown) {
        const message =
          err instanceof Error ? err.message : "Failed to load book";
        setError(message);
      } finally {
        setLoading(false);
      }
    }
    if (bookId) fetchBook();
  }, [bookId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="text-muted-foreground">Loading book details...</div>
      </div>
    );
  }

  if (error || !book) {
    return (
      <div className="space-y-4">
        <Link href="/admin/books">
          <Button variant="ghost" size="sm">
            &larr; Back to Books
          </Button>
        </Link>
        <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-800 dark:bg-red-950/30 dark:text-red-400">
          {error ?? "Book not found."}
        </div>
      </div>
    );
  }

  const sortedPages = [...book.pages].sort(
    (a, b) => a.page_number - b.page_number
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link href="/admin/books">
            <Button variant="ghost" size="sm">
              &larr; Back
            </Button>
          </Link>
          <h1 className="text-2xl font-bold">Book Detail</h1>
        </div>
        <StatusBadge status={book.status} />
      </div>

      {/* Metadata */}
      <Card>
        <CardContent className="pt-0">
          <h2 className="mb-4 text-lg font-semibold">Metadata</h2>
          <dl className="grid grid-cols-1 gap-x-8 gap-y-3 sm:grid-cols-2">
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Book ID
              </dt>
              <dd className="mt-0.5 text-sm font-mono break-all">
                {book.id}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Kid Name
              </dt>
              <dd className="mt-0.5 text-sm">{book.kid_name}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Kid Age
              </dt>
              <dd className="mt-0.5 text-sm">{book.kid_age}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Theme
              </dt>
              <dd className="mt-0.5 text-sm">{book.theme}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Status
              </dt>
              <dd className="mt-0.5">
                <StatusBadge status={book.status} />
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                User Email
              </dt>
              <dd className="mt-0.5 text-sm">{book.user_email}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                Created At
              </dt>
              <dd className="mt-0.5 text-sm">
                {new Date(book.created_at).toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-muted-foreground">
                PDF
              </dt>
              <dd className="mt-0.5 text-sm">
                {book.pdf_url ? (
                  <a
                    href={book.pdf_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary underline underline-offset-4 hover:text-primary/80"
                  >
                    Download PDF
                  </a>
                ) : (
                  <span className="text-muted-foreground">Not available</span>
                )}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Model Logs */}
      {book.pipeline_state?.model_logs && book.pipeline_state.model_logs.length > 0 && (
        <Card>
          <CardContent className="pt-0">
            <h2 className="mb-4 text-lg font-semibold">
              Model Interactions ({book.pipeline_state.model_logs.length})
            </h2>
            <div className="space-y-3">
              {book.pipeline_state.model_logs.map((log: ModelLog, i: number) => (
                <details key={i} className="rounded-md border">
                  <summary className="flex cursor-pointer items-center gap-3 px-4 py-3 text-sm hover:bg-muted/50">
                    <span className="rounded bg-primary/10 px-2 py-0.5 text-xs font-semibold text-primary">
                      {log.step}
                    </span>
                    <span className="font-mono text-xs text-muted-foreground">
                      {log.model}
                    </span>
                    <span className="ml-auto text-xs text-muted-foreground">
                      {log.output.length > 80
                        ? log.output.slice(0, 80) + "..."
                        : log.output.startsWith("[") ? "JSON response" : log.output.slice(0, 80)}
                    </span>
                  </summary>
                  <div className="border-t px-4 py-3 space-y-3">
                    <div>
                      <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                        Input Prompt
                      </h4>
                      <pre className="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs font-mono whitespace-pre-wrap">
                        {log.input}
                      </pre>
                    </div>
                    <div>
                      <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                        Output
                      </h4>
                      <pre className="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs font-mono whitespace-pre-wrap">
                        {log.output}
                      </pre>
                    </div>
                  </div>
                </details>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Pipeline State (other fields) */}
      {book.pipeline_state && (() => {
        const { model_logs, ...rest } = book.pipeline_state;
        return Object.keys(rest).length > 0 ? (
          <Card>
            <CardContent className="pt-0">
              <details>
                <summary className="cursor-pointer text-lg font-semibold select-none">
                  Pipeline State
                </summary>
                <pre className="mt-3 max-h-96 overflow-auto rounded-md bg-muted p-4 text-xs font-mono">
                  {JSON.stringify(rest, null, 2)}
                </pre>
              </details>
            </CardContent>
          </Card>
        ) : null;
      })()}

      {/* Pages */}
      <Card>
        <CardContent className="pt-0">
          <h2 className="mb-4 text-lg font-semibold">
            Pages ({sortedPages.length})
          </h2>

          {sortedPages.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No pages generated yet.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left">
                    <th className="pb-2 pr-4 font-medium text-muted-foreground">
                      #
                    </th>
                    <th className="pb-2 pr-4 font-medium text-muted-foreground">
                      Story Text
                    </th>
                    <th className="pb-2 pr-4 font-medium text-muted-foreground">
                      Image Prompt
                    </th>
                    <th className="pb-2 font-medium text-muted-foreground">
                      Image
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {sortedPages.map((page) => (
                    <tr key={page.id} className="align-top">
                      <td className="py-3 pr-4 font-mono text-muted-foreground">
                        {page.page_number}
                      </td>
                      <td className="py-3 pr-4 max-w-md">
                        <p className="line-clamp-4 whitespace-pre-wrap">
                          {page.story_text}
                        </p>
                      </td>
                      <td className="py-3 pr-4 max-w-xs">
                        {page.image_prompt ? (
                          <p className="line-clamp-3 text-muted-foreground whitespace-pre-wrap">
                            {page.image_prompt}
                          </p>
                        ) : (
                          <span className="text-muted-foreground">--</span>
                        )}
                      </td>
                      <td className="py-3">
                        {page.image_url ? (
                          <a
                            href={page.image_url}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            {/* eslint-disable-next-line @next/next/no-img-element */}
                            <img
                              src={page.image_url}
                              alt={`Page ${page.page_number}`}
                              className="h-16 w-16 rounded object-cover border hover:opacity-80 transition-opacity"
                            />
                          </a>
                        ) : (
                          <span className="text-muted-foreground text-xs">
                            No image
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
