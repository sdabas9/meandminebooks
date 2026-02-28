export type Theme =
  // Morals
  | "kindness"
  | "honesty"
  | "courage"
  | "sharing"
  | "empathy"
  | "patience"
  | "gratitude"
  | "respect"
  // Fun / Adventure
  | "adventure"
  | "mystery"
  | "fantasy"
  | "space"
  | "dinosaurs"
  | "pirates"
  | "superheroes"
  // Educational
  | "science"
  | "nature"
  | "animals"
  | "friendship"
  | "creativity";

export type BookStatus = "pending" | "generating" | "completed" | "failed";

export interface Book {
  id: string;
  kid_name: string;
  kid_age: number;
  theme: Theme;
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
  is_admin: boolean;
}

export interface AdminBook {
  id: string;
  kid_name: string;
  kid_age: number;
  theme: string;
  status: BookStatus;
  pdf_url: string | null;
  pipeline_state: Record<string, unknown> | null;
  created_at: string;
  user_email: string;
}

export interface AdminUser {
  id: string;
  email: string;
  name: string;
  is_admin: boolean;
  created_at: string;
  book_count: number;
}

export interface ModelConfig {
  story_model_provider: string;
  openai_story_model: string;
  anthropic_story_model: string;
  vision_model_provider: string;
  google_vision_model: string;
  image_model_provider: string;
  google_image_model: string;
  google_nano_banana_image_model: string;
  openai_image_model: string;
  generator_style_reference_url: string;
  style_reference_url: string;
  story_writer_style: string;
  test_image_limit: number;
  debug_pdf: boolean;
}
