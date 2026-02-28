"use client";

import { useEffect, useState, useCallback } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ModelConfig } from "@/types";

const PROMPT_KEYS = [
  "story_writer",
  "story_editor",
  "story_rewriter",
  "character_sheet",
  "art_director",
  "image_generator",
  "image_illustrator",
] as const;

type PromptKey = (typeof PROMPT_KEYS)[number];

const LABELS: Record<PromptKey, string> = {
  story_writer: "Story Writer",
  story_rewriter: "Story Rewriter",
  story_editor: "Story Editor",
  character_sheet: "Character Sheet",
  art_director: "Art Director",
  image_generator: "Image Generator",
  image_illustrator: "Image Illustrator",
};

const DESCRIPTIONS: Record<PromptKey, string> = {
  story_writer: "Generates the initial 16-page story draft from user input.",
  story_rewriter: "Revises the story based on editor feedback while keeping structure.",
  story_editor: "Reviews the story and provides diagnostic feedback without rewriting.",
  character_sheet: "Analyzes a reference photo to create a character description.",
  art_director: "Creates one image generation prompt per story page.",
  image_generator: "Combines art direction with character description for final image prompt.",
  image_illustrator: "Re-renders raw generated images in the target illustration style using the style reference.",
};

type PromptMeta = {
  inputs: string[];
  output: string;
  outputFormat: string;
};

const PROMPT_META: Record<PromptKey, PromptMeta> = {
  story_writer: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{theme}", "{setting}", "{objects}"],
    output: "story_text",
    outputFormat: "Plain prose (~1000 words) — a complete flowing story, no page breaks",
  },
  story_editor: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{theme}", "{setting}", "{objects}", "{story_text}"],
    output: "editor_feedback",
    outputFormat: "JSON object with keys: whats_working (string), whats_to_improve (string), revision_checklist (string[])",
  },
  story_rewriter: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{theme}", "{setting}", "{objects}", "{story_text}", "{editor_feedback}"],
    output: "story_text",
    outputFormat: "Plain prose (~1000 words) — revised story, no page breaks",
  },
  character_sheet: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{story_text}"],
    output: "character_description",
    outputFormat: "Plain text with sections: Main Character (clothing/accessories only), Supporting Characters (full appearance), Recurring Objects & Settings",
  },
  art_director: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{story_text}"],
    output: "story_pages + image_prompts",
    outputFormat: "JSON array of {page_number, text, image_prompt} — breaks story into 16 pages with image prompts",
  },
  image_generator: {
    inputs: ["{kid_name}", "{kid_age}", "{kid_gender}", "{art_director_prompt}", "{character_description}"],
    output: "raw_image_urls",
    outputFormat: "Used as prompt for raw image generation API (+ reference photo, no style ref)",
  },
  image_illustrator: {
    inputs: [],
    output: "image_urls",
    outputFormat: "Static prompt — instructs model to redraw raw image in the style reference's art style",
  },
};

// Which model category each prompt uses
type ModelCategory = "story" | "vision" | "image";

const PROMPT_MODEL_CATEGORY: Record<PromptKey, ModelCategory> = {
  story_writer: "story",
  story_editor: "story",
  story_rewriter: "story",
  character_sheet: "vision",
  art_director: "story",
  image_generator: "image",
  image_illustrator: "image",
};

const PROVIDER_OPTIONS: Record<ModelCategory, { value: string; label: string }[]> = {
  story: [
    { value: "openai", label: "OpenAI" },
    { value: "anthropic", label: "Anthropic" },
  ],
  vision: [
    { value: "google", label: "Google" },
    { value: "openai", label: "OpenAI" },
    { value: "anthropic", label: "Anthropic" },
  ],
  image: [
    { value: "google", label: "Google" },
    { value: "openai", label: "OpenAI" },
  ],
};

const STORY_WRITER_STYLES = [
  { value: "sensory", label: "Sensory" },
  { value: "structured", label: "Structured" },
  { value: "whimsical", label: "Whimsical" },
  { value: "custom", label: "Custom" },
];

// Map category + provider to the config key for the model ID
function getProviderKey(category: ModelCategory): keyof ModelConfig {
  if (category === "story") return "story_model_provider";
  if (category === "vision") return "vision_model_provider";
  return "image_model_provider";
}

function getModelIdKey(category: ModelCategory, provider: string): keyof ModelConfig | null {
  if (category === "story") {
    if (provider === "openai") return "openai_story_model";
    if (provider === "anthropic") return "anthropic_story_model";
  }
  if (category === "vision") {
    if (provider === "google") return "google_vision_model";
    // vision uses story model IDs for openai/anthropic
    if (provider === "openai") return "openai_story_model";
    if (provider === "anthropic") return "anthropic_story_model";
  }
  if (category === "image") {
    if (provider === "google") return "google_image_model";
    if (provider === "openai") return "openai_image_model";
  }
  return null;
}

type SectionStatus = {
  saving: boolean;
  message: { type: "success" | "error"; text: string } | null;
};

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`shrink-0 transition-transform duration-200 ${
        open ? "rotate-180" : ""
      }`}
    >
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}

export default function AdminPromptsPage() {
  const [prompts, setPrompts] = useState<Record<string, string>>({});
  const [editedPrompts, setEditedPrompts] = useState<Record<string, string>>(
    {}
  );
  const [config, setConfig] = useState<ModelConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const [sectionStatus, setSectionStatus] = useState<
    Record<string, SectionStatus>
  >({});

  const fetchPrompts = useCallback(async () => {
    try {
      const [promptsResp, configResp] = await Promise.all([
        api.get<Record<string, string>>("/admin/prompts"),
        api.get<ModelConfig>("/admin/config"),
      ]);
      setPrompts(promptsResp.data);
      setEditedPrompts(promptsResp.data);
      setConfig(configResp.data);
      setLoadError(null);
    } catch {
      setLoadError("Failed to load prompts.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPrompts();
  }, [fetchPrompts]);

  function toggleSection(key: string) {
    setExpanded((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function updatePrompt(key: string, value: string) {
    setEditedPrompts((prev) => ({ ...prev, [key]: value }));
    setSectionStatus((prev) => ({
      ...prev,
      [key]: { ...prev[key], saving: false, message: null },
    }));
  }

  async function handleSave(key: string) {
    setSectionStatus((prev) => ({
      ...prev,
      [key]: { saving: true, message: null },
    }));

    try {
      await api.put(`/admin/prompts/${key}`, {
        content: editedPrompts[key],
      });
      setPrompts((prev) => ({ ...prev, [key]: editedPrompts[key] }));
      setSectionStatus((prev) => ({
        ...prev,
        [key]: {
          saving: false,
          message: { type: "success", text: "Saved successfully." },
        },
      }));
    } catch {
      setSectionStatus((prev) => ({
        ...prev,
        [key]: {
          saving: false,
          message: { type: "error", text: "Failed to save prompt." },
        },
      }));
    }
  }

  async function handleModelChange(category: ModelCategory, field: keyof ModelConfig, value: string) {
    if (!config) return;
    const updated = { ...config, [field]: value };
    setConfig(updated);
    try {
      await api.put("/admin/config", { [field]: value });
    } catch {
      // revert on failure
      setConfig(config);
    }
  }

  async function handleStyleChange(style: string) {
    if (!config) return;
    const prev = config;
    setConfig({ ...config, story_writer_style: style });
    try {
      await api.put("/admin/config", { story_writer_style: style });
    } catch {
      setConfig(prev);
    }
  }

  function hasChanges(key: string): boolean {
    return editedPrompts[key] !== prompts[key];
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="text-muted-foreground">Loading prompts...</div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="flex h-64 flex-col items-center justify-center gap-4">
        <p className="text-sm font-medium text-red-600 dark:text-red-400">
          {loadError}
        </p>
        <Button variant="outline" onClick={() => { setLoading(true); fetchPrompts(); }}>
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Prompt Editor</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          View and edit the system prompts used by the AI pipeline. Each prompt
          controls a different stage of story and image generation.
        </p>
      </div>

      <div className="space-y-3">
        {PROMPT_KEYS.map((key) => {
          const isOpen = expanded[key] ?? false;
          const status = sectionStatus[key];
          const isStoryWriter = key === "story_writer";
          const activeStyle = config?.story_writer_style ?? "structured";
          const activePromptKey =
            isStoryWriter && activeStyle !== "custom"
              ? `story_writer_${activeStyle}`
              : key;
          const isPresetStyle = isStoryWriter && activeStyle !== "custom";
          const changed = isPresetStyle ? false : hasChanges(key);

          return (
            <Card key={key} className="py-0 overflow-hidden">
              <button
                type="button"
                onClick={() => toggleSection(key)}
                className="flex w-full items-center justify-between px-6 py-4 text-left transition-colors hover:bg-muted/50"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-sm font-semibold">
                      {LABELS[key]}
                    </h2>
                    {changed && (
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-medium text-amber-700 dark:bg-amber-900/30 dark:text-amber-400">
                        Unsaved
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {DESCRIPTIONS[key]}
                  </p>
                </div>
                <ChevronIcon open={isOpen} />
              </button>

              {isOpen && (
                <CardContent className="space-y-4 border-t pb-6">
                  <div className="rounded-md border bg-muted/40 px-4 py-3 text-xs">
                    {/* Model selector */}
                    {config && (() => {
                      const category = PROMPT_MODEL_CATEGORY[key];
                      const providerKey = getProviderKey(category);
                      const currentProvider = String(config[providerKey]);
                      const modelIdKey = getModelIdKey(category, currentProvider);
                      const currentModelId = modelIdKey ? String(config[modelIdKey]) : "";
                      return (
                        <div className="mb-3 flex flex-wrap items-center gap-3">
                          <span className="font-semibold text-muted-foreground">Model:</span>
                          <Select
                            value={currentProvider}
                            onValueChange={(v) => handleModelChange(category, providerKey, v)}
                          >
                            <SelectTrigger className="h-7 w-[130px] text-xs">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              {PROVIDER_OPTIONS[category].map((opt) => (
                                <SelectItem key={opt.value} value={opt.value}>
                                  {opt.label}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                          {modelIdKey && (
                            <Input
                              value={currentModelId}
                              onChange={(e) => {
                                setConfig((prev) => prev ? { ...prev, [modelIdKey]: e.target.value } : prev);
                              }}
                              onBlur={() => {
                                if (modelIdKey) {
                                  handleModelChange(category, modelIdKey, String(config[modelIdKey]));
                                }
                              }}
                              className="h-7 w-[240px] font-mono text-xs"
                              placeholder="Model ID"
                            />
                          )}
                          <span className="text-[10px] text-muted-foreground">
                            Shared by all {category === "story" ? "text" : category} prompts
                          </span>
                        </div>
                      );
                    })()}
                    <div className="flex flex-wrap gap-x-6 gap-y-2">
                      <div>
                        <span className="font-semibold text-muted-foreground">Inputs: </span>
                        {PROMPT_META[key].inputs.map((v) => (
                          <code key={v} className="mr-1.5 rounded bg-primary/10 px-1.5 py-0.5 font-mono text-primary">
                            {v}
                          </code>
                        ))}
                      </div>
                      <div>
                        <span className="font-semibold text-muted-foreground">Stores: </span>
                        <code className="rounded bg-green-100 px-1.5 py-0.5 font-mono text-green-700 dark:bg-green-900/30 dark:text-green-400">
                          {PROMPT_META[key].output}
                        </code>
                      </div>
                    </div>
                    <p className="mt-1.5 text-muted-foreground">
                      <span className="font-semibold">Output format: </span>
                      {PROMPT_META[key].outputFormat}
                    </p>
                  </div>
                  {isStoryWriter && config && (
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-semibold text-muted-foreground">Style:</span>
                      <Select
                        value={activeStyle}
                        onValueChange={handleStyleChange}
                      >
                        <SelectTrigger className="h-8 w-[160px] text-xs">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {STORY_WRITER_STYLES.map((opt) => (
                            <SelectItem key={opt.value} value={opt.value}>
                              {opt.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {isPresetStyle && (
                        <span className="text-[10px] text-muted-foreground">
                          Preset — read only
                        </span>
                      )}
                    </div>
                  )}
                  <Textarea
                    value={
                      isPresetStyle
                        ? (prompts[activePromptKey] ?? "")
                        : (editedPrompts[key] ?? "")
                    }
                    onChange={(e) =>
                      !isPresetStyle && updatePrompt(key, e.target.value)
                    }
                    readOnly={isPresetStyle}
                    rows={20}
                    className={`font-mono text-xs leading-relaxed ${
                      isPresetStyle ? "opacity-60 cursor-default" : ""
                    }`}
                    placeholder={`Enter the ${LABELS[key]} prompt...`}
                  />
                  <div className="flex items-center gap-3">
                    <Button
                      size="sm"
                      onClick={() => handleSave(key)}
                      disabled={status?.saving || !changed}
                    >
                      {status?.saving ? "Saving..." : "Save"}
                    </Button>
                    {changed && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() =>
                          setEditedPrompts((prev) => ({
                            ...prev,
                            [key]: prompts[key],
                          }))
                        }
                      >
                        Discard Changes
                      </Button>
                    )}
                    {status?.message && (
                      <p
                        className={`text-xs font-medium ${
                          status.message.type === "success"
                            ? "text-green-600 dark:text-green-400"
                            : "text-red-600 dark:text-red-400"
                        }`}
                      >
                        {status.message.text}
                      </p>
                    )}
                  </div>
                </CardContent>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
