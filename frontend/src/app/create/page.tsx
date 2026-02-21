"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PhotoUpload } from "@/components/photo-upload";
import { MoralPicker } from "@/components/moral-picker";
import api from "@/lib/api";
import { Moral } from "@/types";

export default function CreateBookPage() {
  const router = useRouter();
  const [kidName, setKidName] = useState("");
  const [kidAge, setKidAge] = useState("");
  const [moral, setMoral] = useState<Moral | null>(null);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handlePhotoSelect(file: File) {
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!photo || !moral) return;

    setLoading(true);
    setError("");

    try {
      const bookResp = await api.post("/books/", {
        kid_name: kidName,
        kid_age: parseInt(kidAge),
        moral,
      });
      const bookId = bookResp.data.id;

      const formData = new FormData();
      formData.append("file", photo);
      await api.post(`/books/${bookId}/photos`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      await api.post(`/books/${bookId}/generate`);

      router.push(`/books/${bookId}`);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">Create a Book</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <Label>Upload a photo of your child</Label>
              <div className="mt-2">
                <PhotoUpload onFileSelect={handlePhotoSelect} preview={preview} />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="kidName">Child&apos;s Name</Label>
                <Input
                  id="kidName"
                  value={kidName}
                  onChange={(e) => setKidName(e.target.value)}
                  placeholder="Luna"
                  required
                />
              </div>
              <div>
                <Label htmlFor="kidAge">Age</Label>
                <Input
                  id="kidAge"
                  type="number"
                  min={1}
                  max={12}
                  value={kidAge}
                  onChange={(e) => setKidAge(e.target.value)}
                  placeholder="5"
                  required
                />
              </div>
            </div>

            <div>
              <Label>What moral should this story teach?</Label>
              <div className="mt-2">
                <MoralPicker value={moral} onChange={setMoral} />
              </div>
            </div>

            {error && <p className="text-sm text-red-500">{error}</p>}

            <Button
              type="submit"
              className="w-full"
              disabled={loading || !photo || !moral || !kidName || !kidAge}
            >
              {loading ? "Creating your book..." : "Create My Book"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
