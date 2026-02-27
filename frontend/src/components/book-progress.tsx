"use client";

import { Progress } from "@/components/ui/progress";

const PIPELINE_STEPS = [
  { key: "story_writer", label: "Writing first draft", icon: "📝" },
  { key: "story_editor", label: "Editor reviewing", icon: "✏️" },
  { key: "story_rewriter", label: "Revising story", icon: "📝" },
  { key: "art_director", label: "Planning illustrations", icon: "🎨" },
  { key: "character_sheet", label: "Designing character", icon: "👤" },
  { key: "image_generator", label: "Generating images", icon: "🖼️" },
  { key: "image_illustrator", label: "Applying art style", icon: "🎨" },
  { key: "pdf_composer", label: "Creating PDF", icon: "📄" },
  { key: "done", label: "Complete!", icon: "✅" },
];

interface BookProgressProps {
  status: string;
  currentStep?: string | null;
  imagesDone?: number;
  totalImages?: number;
}

export function BookProgress({ status, currentStep, imagesDone = 0, totalImages = 0 }: BookProgressProps) {
  if (status === "pending") {
    return (
      <div className="space-y-4 py-8">
        <Progress value={5} className="h-3" />
        <p className="text-center text-sm text-muted-foreground">Queued for generation...</p>
      </div>
    );
  }

  const stepIndex = PIPELINE_STEPS.findIndex((s) => s.key === currentStep);
  const totalSteps = PIPELINE_STEPS.length;
  let progress = stepIndex >= 0 ? ((stepIndex + 1) / totalSteps) * 100 : 10;

  // More granular progress during image generation / illustration
  if ((currentStep === "image_generator" || currentStep === "image_illustrator") && totalImages > 0) {
    const baseProgress = (stepIndex / totalSteps) * 100;
    const stepSize = (1 / totalSteps) * 100;
    progress = baseProgress + (imagesDone / totalImages) * stepSize;
  }

  return (
    <div className="space-y-6 py-8">
      <Progress value={Math.min(progress, 100)} className="h-3" />

      <div className="space-y-2">
        {PIPELINE_STEPS.map((step, i) => {
          const isComplete = i < stepIndex;
          const isCurrent = i === stepIndex;
          const isPending = i > stepIndex;

          return (
            <div
              key={step.key}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm ${
                isCurrent
                  ? "bg-blue-50 font-medium text-blue-700"
                  : isComplete
                    ? "text-green-600"
                    : "text-muted-foreground"
              }`}
            >
              <span className="text-lg">{isComplete ? "✅" : step.icon}</span>
              <span>{step.label}</span>
              {isCurrent && (step.key === "image_generator" || step.key === "image_illustrator") && totalImages > 0 && (
                <span className="ml-auto text-xs">
                  {imagesDone}/{totalImages} images
                </span>
              )}
              {isCurrent && step.key !== "image_generator" && step.key !== "image_illustrator" && (
                <span className="ml-auto animate-pulse text-xs">in progress...</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
