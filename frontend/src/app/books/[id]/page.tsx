"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { BookProgress } from "@/components/book-progress";
import { BookViewer } from "@/components/book-viewer";
import api from "@/lib/api";
import axios from "axios";
import { Book } from "@/types";

interface BookStatus {
  status: string;
  pdf_url: string | null;
  current_step: string | null;
  images_done: number;
  total_images: number;
}

export default function BookDetailPage() {
  const params = useParams();
  const router = useRouter();
  const bookId = params.id as string;
  const [book, setBook] = useState<Book | null>(null);
  const [bookStatus, setBookStatus] = useState<BookStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [retrying, setRetrying] = useState(false);

  useEffect(() => {
    async function fetchBook() {
      try {
        const resp = await api.get(`/books/${bookId}`);
        setBook(resp.data);
      } catch (err) {
        if (axios.isAxiosError(err) && err.response?.status === 401) {
          router.push("/login");
        }
      } finally {
        setLoading(false);
      }
    }
    fetchBook();
  }, [bookId, router]);

  useEffect(() => {
    if (!book || book.status === "completed") return;

    async function pollStatus() {
      try {
        const resp = await api.get(`/books/${bookId}/status`);
        setBookStatus(resp.data);

        if (resp.data.status === "completed" || resp.data.status === "failed") {
          // Refresh full book data
          const bookResp = await api.get(`/books/${bookId}`);
          setBook(bookResp.data);
        }
      } catch {
        // ignore polling errors
      }
    }

    pollStatus();
    const interval = setInterval(pollStatus, 3000);
    return () => clearInterval(interval);
  }, [book?.status, bookId]);

  async function handleRetry() {
    setRetrying(true);
    try {
      await api.post(`/books/${bookId}/generate`);
      const resp = await api.get(`/books/${bookId}`);
      setBook(resp.data);
      setBookStatus(null);
    } catch (err) {
      console.error("Retry failed:", err);
    } finally {
      setRetrying(false);
    }
  }

  if (loading) return <div className="p-12 text-center">Loading...</div>;
  if (!book) return <div className="p-12 text-center">Book not found.</div>;

  const displayStatus = bookStatus?.status || book.status;

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <Card>
        <CardHeader>
          <CardTitle>{book.kid_name}&apos;s Book</CardTitle>
          <p className="text-sm text-muted-foreground">
            A story about {book.theme}
          </p>
        </CardHeader>
        <CardContent>
          {displayStatus === "completed" && book.pages.length > 0 ? (
            <BookViewer pages={book.pages} kidName={book.kid_name} pdfUrl={book.pdf_url} />
          ) : displayStatus === "failed" || displayStatus === "pending" ? (
            <div className="space-y-4 py-8 text-center">
              <p className={displayStatus === "failed" ? "text-red-500" : "text-muted-foreground"}>
                {displayStatus === "failed"
                  ? "Something went wrong generating your book."
                  : "Your book is ready to be generated."}
              </p>
              <Button onClick={handleRetry} disabled={retrying}>
                {retrying ? "Starting..." : displayStatus === "failed" ? "Retry Generation" : "Generate Book"}
              </Button>
            </div>
          ) : (
            <BookProgress
              status={displayStatus}
              currentStep={bookStatus?.current_step}
              imagesDone={bookStatus?.images_done}
              totalImages={bookStatus?.total_images}
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
