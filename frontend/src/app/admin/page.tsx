"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";
import { ModelConfig } from "@/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card, CardContent } from "@/components/ui/card";

const DEFAULT_CONFIG: ModelConfig = {
  story_model_provider: "openai",
  openai_story_model: "",
  anthropic_story_model: "",
  vision_model_provider: "google",
  google_vision_model: "",
  image_model_provider: "google",
  google_image_model: "",
  google_nano_banana_image_model: "",
  openai_image_model: "",
  generator_style_reference_url: "",
  style_reference_url: "",
  story_writer_style: "structured",
  test_image_limit: 0,
  debug_pdf: false,
};

export default function AdminConfigPage() {
  const [config, setConfig] = useState<ModelConfig>(DEFAULT_CONFIG);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingStyle, setUploadingStyle] = useState(false);
  const [uploadingGenStyle, setUploadingGenStyle] = useState(false);
  const [message, setMessage] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  useEffect(() => {
    async function fetchConfig() {
      try {
        const resp = await api.get<ModelConfig>("/admin/config");
        setConfig(resp.data);
      } catch {
        setMessage({ type: "error", text: "Failed to load configuration." });
      } finally {
        setLoading(false);
      }
    }
    fetchConfig();
  }, []);

  function updateField<K extends keyof ModelConfig>(
    key: K,
    value: ModelConfig[K]
  ) {
    setConfig((prev) => ({ ...prev, [key]: value }));
    setMessage(null);
  }

  async function handleGenStyleUpload(file: File) {
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(file.type)) {
      setMessage({ type: "error", text: "Only JPEG, PNG, or WebP images allowed." });
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setMessage({ type: "error", text: "File too large (max 10MB)." });
      return;
    }
    setUploadingGenStyle(true);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const resp = await api.post<{ generator_style_reference_url: string }>(
        "/admin/generator-style-reference",
        formData
      );
      setConfig((prev) => ({
        ...prev,
        generator_style_reference_url: resp.data.generator_style_reference_url,
      }));
      setMessage({ type: "success", text: "Generator style reference uploaded." });
    } catch {
      setMessage({ type: "error", text: "Failed to upload generator style reference." });
    } finally {
      setUploadingGenStyle(false);
    }
  }

  async function handleStyleUpload(file: File) {
    const allowed = ["image/jpeg", "image/png", "image/webp"];
    if (!allowed.includes(file.type)) {
      setMessage({ type: "error", text: "Only JPEG, PNG, or WebP images allowed." });
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setMessage({ type: "error", text: "File too large (max 10MB)." });
      return;
    }
    setUploadingStyle(true);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const resp = await api.post<{ style_reference_url: string }>(
        "/admin/style-reference",
        formData
      );
      setConfig((prev) => ({
        ...prev,
        style_reference_url: resp.data.style_reference_url,
      }));
      setMessage({ type: "success", text: "Style reference uploaded." });
    } catch {
      setMessage({ type: "error", text: "Failed to upload style reference." });
    } finally {
      setUploadingStyle(false);
    }
  }

  async function handleSave() {
    setSaving(true);
    setMessage(null);
    try {
      await api.put("/admin/config", config);
      setMessage({ type: "success", text: "Configuration saved successfully." });
    } catch {
      setMessage({ type: "error", text: "Failed to save configuration." });
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="text-muted-foreground">Loading configuration...</div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Model Configuration</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Configure the AI models used for story generation, vision analysis, and
          image creation.
        </p>
      </div>

      {/* Story Model */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Story Model</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="story_model_provider">Provider</Label>
              <Select
                value={config.story_model_provider}
                onValueChange={(v) => updateField("story_model_provider", v)}
              >
                <SelectTrigger id="story_model_provider" className="w-full">
                  <SelectValue placeholder="Select provider" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="openai">OpenAI</SelectItem>
                  <SelectItem value="anthropic">Anthropic</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="openai_story_model">OpenAI Story Model</Label>
              <Input
                id="openai_story_model"
                value={config.openai_story_model}
                onChange={(e) =>
                  updateField("openai_story_model", e.target.value)
                }
                placeholder="e.g. gpt-4o"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="anthropic_story_model">Anthropic Story Model</Label>
              <Input
                id="anthropic_story_model"
                value={config.anthropic_story_model}
                onChange={(e) =>
                  updateField("anthropic_story_model", e.target.value)
                }
                placeholder="e.g. claude-sonnet-4-20250514"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Vision Model */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Vision Model</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="vision_model_provider">Provider</Label>
              <Select
                value={config.vision_model_provider}
                onValueChange={(v) => updateField("vision_model_provider", v)}
              >
                <SelectTrigger id="vision_model_provider" className="w-full">
                  <SelectValue placeholder="Select provider" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="google">Google</SelectItem>
                  <SelectItem value="openai">OpenAI</SelectItem>
                  <SelectItem value="anthropic">Anthropic</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="google_vision_model">Google Vision Model</Label>
              <Input
                id="google_vision_model"
                value={config.google_vision_model}
                onChange={(e) =>
                  updateField("google_vision_model", e.target.value)
                }
                placeholder="e.g. gemini-2.0-flash"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Image Model */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Image Model</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="image_model_provider">Provider</Label>
              <Select
                value={config.image_model_provider}
                onValueChange={(v) => updateField("image_model_provider", v)}
              >
                <SelectTrigger id="image_model_provider" className="w-full">
                  <SelectValue placeholder="Select provider" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="google">Google</SelectItem>
                  <SelectItem value="google_nano_banana">Google Nano Banana 2</SelectItem>
                  <SelectItem value="openai">OpenAI</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-2">
              <Label htmlFor="google_image_model">Google Image Model</Label>
              <Input
                id="google_image_model"
                value={config.google_image_model}
                onChange={(e) =>
                  updateField("google_image_model", e.target.value)
                }
                placeholder="e.g. gemini-3-pro-image-preview"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="google_nano_banana_image_model">Nano Banana 2 Model</Label>
              <Input
                id="google_nano_banana_image_model"
                value={config.google_nano_banana_image_model}
                onChange={(e) =>
                  updateField("google_nano_banana_image_model", e.target.value)
                }
                placeholder="e.g. gemini-3.1-flash-image-preview"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="openai_image_model">OpenAI Image Model</Label>
              <Input
                id="openai_image_model"
                value={config.openai_image_model}
                onChange={(e) =>
                  updateField("openai_image_model", e.target.value)
                }
                placeholder="e.g. gpt-image-1"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Generator Style Reference (Step 1) */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Generator Style Reference</h2>
          <p className="text-sm text-muted-foreground">
            Step 1 — Upload a reference image to guide the visual style of raw
            generated images (e.g. a photo with the desired look and feel).
          </p>

          {config.generator_style_reference_url && (
            <div className="overflow-hidden rounded-lg border">
              <img
                src={config.generator_style_reference_url}
                alt="Generator style reference"
                className="h-48 w-full object-cover"
              />
            </div>
          )}

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              disabled={uploadingGenStyle}
              onClick={() => {
                const input = document.createElement("input");
                input.type = "file";
                input.accept = "image/jpeg,image/png,image/webp";
                input.onchange = (e) => {
                  const file = (e.target as HTMLInputElement).files?.[0];
                  if (file) handleGenStyleUpload(file);
                };
                input.click();
              }}
            >
              {uploadingGenStyle
                ? "Uploading..."
                : config.generator_style_reference_url
                  ? "Replace Image"
                  : "Upload Image"}
            </Button>
            {config.generator_style_reference_url && (
              <span className="text-xs text-muted-foreground truncate max-w-xs">
                {config.generator_style_reference_url.split("/").pop()}
              </span>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Illustrator Style Reference (Step 2) */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Illustrator Style Reference</h2>
          <p className="text-sm text-muted-foreground">
            Step 2 — Upload an illustration to use as the art style for the
            final illustrated images.
          </p>

          {config.style_reference_url && (
            <div className="overflow-hidden rounded-lg border">
              <img
                src={config.style_reference_url}
                alt="Style reference"
                className="h-48 w-full object-cover"
              />
            </div>
          )}

          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              disabled={uploadingStyle}
              onClick={() => {
                const input = document.createElement("input");
                input.type = "file";
                input.accept = "image/jpeg,image/png,image/webp";
                input.onchange = (e) => {
                  const file = (e.target as HTMLInputElement).files?.[0];
                  if (file) handleStyleUpload(file);
                };
                input.click();
              }}
            >
              {uploadingStyle
                ? "Uploading..."
                : config.style_reference_url
                  ? "Replace Image"
                  : "Upload Image"}
            </Button>
            {config.style_reference_url && (
              <span className="text-xs text-muted-foreground truncate max-w-xs">
                {config.style_reference_url.split("/").pop()}
              </span>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Testing */}
      <Card>
        <CardContent className="space-y-5 pt-6">
          <h2 className="text-lg font-semibold">Testing</h2>
          <div className="max-w-xs space-y-2">
            <Label htmlFor="test_image_limit">Test Image Limit</Label>
            <Input
              id="test_image_limit"
              type="number"
              min={0}
              value={config.test_image_limit}
              onChange={(e) =>
                updateField(
                  "test_image_limit",
                  parseInt(e.target.value, 10) || 0
                )
              }
              placeholder="0 = no limit"
            />
            <p className="text-xs text-muted-foreground">
              Limit the number of images generated during testing. Set to 0 for
              no limit.
            </p>
          </div>
          <div className="flex items-center gap-3 pt-2">
            <input
              id="debug_pdf"
              type="checkbox"
              checked={config.debug_pdf}
              onChange={(e) => updateField("debug_pdf", e.target.checked)}
              className="h-4 w-4 rounded border-gray-300"
            />
            <div>
              <Label htmlFor="debug_pdf">Debug PDF Mode</Label>
              <p className="text-xs text-muted-foreground">
                Include all reference images (kid photo, character refs, style
                ref, raw image) alongside the final illustration on each page.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Actions */}
      <div className="flex items-center gap-4">
        <Button onClick={handleSave} disabled={saving}>
          {saving ? "Saving..." : "Save Configuration"}
        </Button>
        {message && (
          <p
            className={`text-sm font-medium ${
              message.type === "success"
                ? "text-green-600 dark:text-green-400"
                : "text-red-600 dark:text-red-400"
            }`}
          >
            {message.text}
          </p>
        )}
      </div>
    </div>
  );
}
