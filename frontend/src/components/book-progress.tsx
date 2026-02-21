"use client";

import { Progress } from "@/components/ui/progress";
import { BookStatus } from "@/types";

const STEPS = [
  { key: "pending", label: "Queued" },
  { key: "generating", label: "Creating your book..." },
  { key: "completed", label: "Done!" },
];

interface BookProgressProps {
  status: BookStatus;
}

export function BookProgress({ status }: BookProgressProps) {
  const stepIndex = STEPS.findIndex((s) => s.key === status);
  const progress = status === "completed" ? 100 : status === "generating" ? 50 : 10;

  return (
    <div className="space-y-4">
      <Progress value={progress} className="h-3" />
      <div className="flex justify-between text-sm text-muted-foreground">
        {STEPS.map((step, i) => (
          <span
            key={step.key}
            className={i <= stepIndex ? "font-medium text-primary" : ""}
          >
            {step.label}
          </span>
        ))}
      </div>
      {status === "generating" && (
        <p className="text-center text-sm text-muted-foreground">
          This takes about 10-20 minutes. We will show the book when it is ready!
        </p>
      )}
    </div>
  );
}
