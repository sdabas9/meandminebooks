export type Moral =
  | "kindness"
  | "honesty"
  | "courage"
  | "sharing"
  | "empathy"
  | "patience"
  | "gratitude"
  | "respect";

export type BookStatus = "pending" | "generating" | "completed" | "failed";

export interface Book {
  id: string;
  kid_name: string;
  kid_age: number;
  moral: Moral;
  status: BookStatus;
  pdf_url: string | null;
  created_at: string;
  pages: BookPage[];
}

export interface BookPage {
  id: string;
  page_number: number;
  story_text: string;
  image_prompt: string | null;
  image_url: string | null;
}

export interface User {
  id: string;
  email: string;
  name: string;
}
