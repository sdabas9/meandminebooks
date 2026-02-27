"use client";

import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import api from "@/lib/api";
import axios from "axios";
import { AdminBook, BookStatus } from "@/types";

const statusOptions: { label: string; value: string }[] = [
  { label: "All", value: "all" },
  { label: "Pending", value: "pending" },
  { label: "Generating", value: "generating" },
  { label: "Completed", value: "completed" },
  { label: "Failed", value: "failed" },
];

function StatusBadge({ status }: { status: BookStatus }) {
  const classes: Record<BookStatus, string> = {
    completed: "bg-green-100 text-green-700",
    generating: "bg-yellow-100 text-yellow-700",
    failed: "bg-red-100 text-red-700",
    pending: "bg-gray-100 text-gray-700",
  };

  return (
    <span
      className={`inline-block rounded-full px-3 py-1 text-xs font-medium ${classes[status]}`}
    >
      {status}
    </span>
  );
}

export default function AdminBooksPage() {
  const router = useRouter();
  const [books, setBooks] = useState<AdminBook[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("all");

  const fetchBooks = useCallback(async () => {
    setLoading(true);
    try {
      const params = statusFilter !== "all" ? { status: statusFilter } : {};
      const resp = await api.get("/admin/books", { params });
      setBooks(resp.data);
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        router.push("/login");
        return;
      }
    } finally {
      setLoading(false);
    }
  }, [statusFilter, router]);

  useEffect(() => {
    fetchBooks();
  }, [fetchBooks]);

  async function handleRetry(e: React.MouseEvent, bookId: string) {
    e.stopPropagation();
    try {
      await api.post(`/admin/books/${bookId}/retry`);
      fetchBooks();
    } catch {
      // silently fail
    }
  }

  async function handleDelete(e: React.MouseEvent, bookId: string) {
    e.stopPropagation();
    if (!window.confirm("Are you sure you want to delete this book?")) return;
    try {
      await api.delete(`/admin/books/${bookId}`);
      fetchBooks();
    } catch {
      // silently fail
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Book Management</h1>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            {statusOptions.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {loading ? (
        <div className="py-12 text-center text-muted-foreground">
          Loading books...
        </div>
      ) : books.length === 0 ? (
        <div className="py-12 text-center text-muted-foreground">
          No books found.
        </div>
      ) : (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b bg-muted/50">
                    <th className="px-4 py-3 text-left font-medium">
                      Kid Name
                    </th>
                    <th className="px-4 py-3 text-left font-medium">Theme</th>
                    <th className="px-4 py-3 text-left font-medium">Status</th>
                    <th className="px-4 py-3 text-left font-medium">
                      User Email
                    </th>
                    <th className="px-4 py-3 text-left font-medium">
                      Created
                    </th>
                    <th className="px-4 py-3 text-right font-medium">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {books.map((book) => (
                    <tr
                      key={book.id}
                      className="cursor-pointer border-b transition-colors hover:bg-muted/30 last:border-b-0"
                      onClick={() => router.push(`/admin/books/${book.id}`)}
                    >
                      <td className="px-4 py-3 font-medium">
                        {book.kid_name}
                      </td>
                      <td className="px-4 py-3 capitalize">{book.theme}</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={book.status} />
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">
                        {book.user_email}
                      </td>
                      <td className="px-4 py-3 text-muted-foreground">
                        {new Date(book.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-2">
                          {book.status === "failed" && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={(e) => handleRetry(e, book.id)}
                            >
                              Retry
                            </Button>
                          )}
                          <Link
                            href={`/admin/books/${book.id}`}
                            onClick={(e) => e.stopPropagation()}
                          >
                            <Button size="sm" variant="outline">
                              View
                            </Button>
                          </Link>
                          <Button
                            size="sm"
                            variant="destructive"
                            onClick={(e) => handleDelete(e, book.id)}
                          >
                            Delete
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
