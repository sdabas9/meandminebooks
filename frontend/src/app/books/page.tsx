"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import axios from "axios";
import { Book } from "@/types";

export default function BooksListPage() {
  const router = useRouter();
  const [books, setBooks] = useState<Book[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchBooks() {
      try {
        const resp = await api.get("/books/");
        setBooks(resp.data);
      } catch (err) {
        if (axios.isAxiosError(err) && err.response?.status === 401) {
          router.push("/login");
          return;
        }
      } finally {
        setLoading(false);
      }
    }
    fetchBooks();
  }, [router]);

  if (loading) return <div className="p-12 text-center">Loading...</div>;

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold">My Books</h1>
        <Link href="/create">
          <Button>Create New Book</Button>
        </Link>
      </div>

      {books.length === 0 ? (
        <p className="text-center text-muted-foreground">
          You have not created any books yet.
        </p>
      ) : (
        <div className="space-y-4">
          {books.map((book) => (
            <Link key={book.id} href={`/books/${book.id}`}>
              <Card className="cursor-pointer transition-shadow hover:shadow-md">
                <CardContent className="flex items-center justify-between p-4">
                  <div>
                    <p className="font-medium">{book.kid_name}&apos;s Book</p>
                    <p className="text-sm text-muted-foreground">
                      {book.theme} - {new Date(book.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      book.status === "completed"
                        ? "bg-green-100 text-green-700"
                        : book.status === "generating"
                          ? "bg-yellow-100 text-yellow-700"
                          : book.status === "failed"
                            ? "bg-red-100 text-red-700"
                            : "bg-gray-100 text-gray-700"
                    }`}
                  >
                    {book.status}
                  </span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
