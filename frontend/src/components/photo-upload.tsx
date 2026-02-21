"use client";

import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";

interface PhotoUploadProps {
  onFileSelect: (file: File) => void;
  preview: string | null;
}

export function PhotoUpload({ onFileSelect, preview }: PhotoUploadProps) {
  const [dragActive, setDragActive] = useState(false);

  const handleFile = useCallback(
    (file: File) => {
      const allowed = ["image/jpeg", "image/png", "image/webp"];
      if (!allowed.includes(file.type)) {
        alert("Please upload a JPEG, PNG, or WebP image.");
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        alert("File must be under 10MB.");
        return;
      }
      onFileSelect(file);
    },
    [onFileSelect]
  );

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
      onDragLeave={() => setDragActive(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragActive(false);
        if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
      }}
      className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
        dragActive ? "border-primary bg-primary/5" : "border-muted"
      }`}
    >
      {preview ? (
        <img src={preview} alt="Preview" className="mb-4 h-48 w-48 rounded-lg object-cover" />
      ) : (
        <div className="mb-4 text-4xl text-muted-foreground">{"\uD83D\uDCF7"}</div>
      )}
      <p className="mb-2 text-sm text-muted-foreground">
        Drag and drop a photo, or click to browse
      </p>
      <Button
        type="button"
        variant="outline"
        onClick={() => {
          const input = document.createElement("input");
          input.type = "file";
          input.accept = "image/jpeg,image/png,image/webp";
          input.onchange = (e) => {
            const file = (e.target as HTMLInputElement).files?.[0];
            if (file) handleFile(file);
          };
          input.click();
        }}
      >
        Choose Photo
      </Button>
    </div>
  );
}
