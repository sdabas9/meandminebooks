"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PhotoUpload } from "@/components/photo-upload";
import { ThemePicker } from "@/components/theme-picker";
import axios from "axios";
import api from "@/lib/api";
import { Theme } from "@/types";

const GENDER_OPTIONS = [
  { value: "boy", label: "Boy" },
  { value: "girl", label: "Girl" },
];

export default function CreateBookPage() {
  const router = useRouter();
  const [kidName, setKidName] = useState("");
  const [kidAge, setKidAge] = useState("");
  const [kidGender, setKidGender] = useState("boy");
  const [theme, setTheme] = useState<Theme | null>(null);
  const [setting, setSetting] = useState("");
  const [objects, setObjects] = useState("");
  const [couponCode, setCouponCode] = useState("");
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
    if (!photo || !theme) return;

    setLoading(true);
    setError("");

    try {
      const bookResp = await api.post("/books/", {
        kid_name: kidName,
        kid_age: parseInt(kidAge),
        kid_gender: kidGender,
        theme,
        setting: setting || null,
        objects: objects || null,
        coupon_code: couponCode.trim(),
      });
      const bookId = bookResp.data.id;

      const formData = new FormData();
      formData.append("file", photo);
      await api.post(`/books/${bookId}/photos`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      await api.post(`/books/${bookId}/generate`);

      router.push(`/books/${bookId}`);
    } catch (err: unknown) {
      if (axios.isAxiosError(err)) {
        if (err.response?.status === 401) {
          router.push("/login");
          return;
        }
        setError(err.response?.data?.detail || "Something went wrong. Please try again.");
      } else {
        setError("Something went wrong. Please try again.");
      }
      console.error("Create book error:", err);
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

            <div className="grid grid-cols-3 gap-4">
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
              <div>
                <Label htmlFor="kidGender">Gender</Label>
                <div className="mt-1 flex gap-2">
                  {GENDER_OPTIONS.map((opt) => (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => setKidGender(opt.value)}
                      className={`flex-1 rounded-md border px-3 py-2 text-sm transition-colors ${
                        kidGender === opt.value
                          ? "border-primary bg-primary text-primary-foreground"
                          : "border-input bg-background hover:bg-accent"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div>
              <Label>What theme should this story have?</Label>
              <div className="mt-2">
                <ThemePicker value={theme} onChange={setTheme} />
              </div>
            </div>

            <div>
              <Label htmlFor="setting">Story Setting <span className="text-muted-foreground">(optional)</span></Label>
              <Input
                id="setting"
                value={setting}
                onChange={(e) => setSetting(e.target.value)}
                placeholder="e.g. park, school, forest, beach"
              />
            </div>

            <div>
              <Label htmlFor="objects">Objects to Include <span className="text-muted-foreground">(optional)</span></Label>
              <Input
                id="objects"
                value={objects}
                onChange={(e) => setObjects(e.target.value)}
                placeholder="e.g. swings, slide, dinosaur, bicycle"
              />
            </div>

            <div>
              <Label htmlFor="couponCode">Coupon Code</Label>
              <Input
                id="couponCode"
                value={couponCode}
                onChange={(e) => setCouponCode(e.target.value.toUpperCase())}
                placeholder="e.g. ABC123"
                maxLength={6}
                required
              />
            </div>

            {error && <p className="text-sm text-red-500">{error}</p>}

            <Button
              type="submit"
              className="w-full"
              disabled={loading || !photo || !theme || !kidName || !kidAge || couponCode.trim().length !== 6}
            >
              {loading ? "Creating your book..." : "Create My Book"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
