"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BookProgress } from "@/components/book-progress";
import { BookViewer } from "@/components/book-viewer";
import api from "@/lib/api";
import { Book } from "@/types";

export default function BookDetailPage() {
  const params = useParams();
  const bookId = params.id as string;
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchBook() {
      try {
        const resp = await api.get(`/books/${bookId}`);
        setBook(resp.data);
      } finally {
        setLoading(false);
      }
    }
    fetchBook();
  }, [bookId]);

  useEffect(() => {
    if (!book || book.status === "completed" || book.status === "failed") return;

    const interval = setInterval(async () => {
      try {
        const resp = await api.get(`/books/${bookId}`);
        setBook(resp.data);
        if (resp.data.status === "completed" || resp.data.status === "failed") {
          clearInterval(interval);
        }
      } catch {
        // ignore polling errors
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [book?.status, bookId]);

  if (loading) return <div className="p-12 text-center">Loading...</div>;
  if (!book) return <div className="p-12 text-center">Book not found.</div>;

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <Card>
        <CardHeader>
          <CardTitle>{book.kid_name}&apos;s Book</CardTitle>
          <p className="text-sm text-muted-foreground">
            A story about {book.moral}
          </p>
        </CardHeader>
        <CardContent>
          {book.status === "completed" && book.pages.length > 0 ? (
            <BookViewer pages={book.pages} kidName={book.kid_name} pdfUrl={book.pdf_url} />
          ) : book.status === "failed" ? (
            <p className="text-center text-red-500">
              Something went wrong generating your book. Please try again.
            </p>
          ) : (
            <BookProgress status={book.status} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
