"use client";

import { Moral } from "@/types";

const MORALS: { value: Moral; label: string; emoji: string }[] = [
  { value: "kindness", label: "Kindness", emoji: "\u2764\uFE0F" },
  { value: "honesty", label: "Honesty", emoji: "\u2B50" },
  { value: "courage", label: "Courage", emoji: "\uD83E\uDD81" },
  { value: "sharing", label: "Sharing", emoji: "\uD83E\uDD1D" },
  { value: "empathy", label: "Empathy", emoji: "\uD83E\uDD17" },
  { value: "patience", label: "Patience", emoji: "\uD83C\uDF3F" },
  { value: "gratitude", label: "Gratitude", emoji: "\uD83D\uDE4F" },
  { value: "respect", label: "Respect", emoji: "\uD83C\uDF1F" },
];

interface MoralPickerProps {
  value: Moral | null;
  onChange: (moral: Moral) => void;
}

export function MoralPicker({ value, onChange }: MoralPickerProps) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {MORALS.map((moral) => (
        <button
          key={moral.value}
          type="button"
          onClick={() => onChange(moral.value)}
          className={`rounded-lg border-2 p-4 text-center transition-all hover:border-primary ${
            value === moral.value
              ? "border-primary bg-primary/10"
              : "border-muted"
          }`}
        >
          <div className="text-2xl">{moral.emoji}</div>
          <div className="mt-1 text-sm font-medium">{moral.label}</div>
        </button>
      ))}
    </div>
  );
}
