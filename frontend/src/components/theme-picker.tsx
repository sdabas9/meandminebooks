"use client";

import { Theme } from "@/types";

interface ThemeOption {
  value: Theme;
  label: string;
  emoji: string;
}

const THEME_GROUPS: { heading: string; themes: ThemeOption[] }[] = [
  {
    heading: "Morals",
    themes: [
      { value: "kindness", label: "Kindness", emoji: "\u2764\uFE0F" },
      { value: "honesty", label: "Honesty", emoji: "\u2B50" },
      { value: "courage", label: "Courage", emoji: "\uD83E\uDD81" },
      { value: "sharing", label: "Sharing", emoji: "\uD83E\uDD1D" },
      { value: "empathy", label: "Empathy", emoji: "\uD83E\uDD17" },
      { value: "patience", label: "Patience", emoji: "\uD83C\uDF3F" },
      { value: "gratitude", label: "Gratitude", emoji: "\uD83D\uDE4F" },
      { value: "respect", label: "Respect", emoji: "\uD83C\uDF1F" },
    ],
  },
  {
    heading: "Fun & Adventure",
    themes: [
      { value: "adventure", label: "Adventure", emoji: "\uD83C\uDFD4\uFE0F" },
      { value: "mystery", label: "Mystery", emoji: "\uD83D\uDD0D" },
      { value: "fantasy", label: "Fantasy", emoji: "\uD83E\uDDD9" },
      { value: "space", label: "Space", emoji: "\uD83D\uDE80" },
      { value: "dinosaurs", label: "Dinosaurs", emoji: "\uD83E\uDD96" },
      { value: "pirates", label: "Pirates", emoji: "\uD83C\uDFF4\u200D\u2620\uFE0F" },
      { value: "superheroes", label: "Superheroes", emoji: "\uD83E\uDDB8" },
    ],
  },
  {
    heading: "Educational",
    themes: [
      { value: "science", label: "Science", emoji: "\uD83E\uDD2F" },
      { value: "nature", label: "Nature", emoji: "\uD83C\uDF3B" },
      { value: "animals", label: "Animals", emoji: "\uD83D\uDC3E" },
      { value: "friendship", label: "Friendship", emoji: "\uD83D\uDC9B" },
      { value: "creativity", label: "Creativity", emoji: "\uD83C\uDFA8" },
    ],
  },
];

interface ThemePickerProps {
  value: Theme | null;
  onChange: (theme: Theme) => void;
}

export function ThemePicker({ value, onChange }: ThemePickerProps) {
  return (
    <div className="space-y-4">
      {THEME_GROUPS.map((group) => (
        <div key={group.heading}>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            {group.heading}
          </h4>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {group.themes.map((theme) => (
              <button
                key={theme.value}
                type="button"
                onClick={() => onChange(theme.value)}
                className={`rounded-lg border-2 p-4 text-center transition-all hover:border-primary ${
                  value === theme.value
                    ? "border-primary bg-primary/10"
                    : "border-muted"
                }`}
              >
                <div className="text-2xl">{theme.emoji}</div>
                <div className="mt-1 text-sm font-medium">{theme.label}</div>
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
