# meandminebooks — Design Document

## Overview

A web application where parents upload a photo of their kid, select a moral/lesson, and receive a 15-20 page photorealistic AI-generated personalized children's book. Available as a digital PDF and (later) a physical printed book.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 15 (App Router), Tailwind CSS, shadcn/ui |
| Backend | Python FastAPI |
| Database | PostgreSQL (Neon) |
| Auth | NextAuth.js (frontend) + JWT verification (backend) |
| File Storage | AWS S3 or Supabase Storage |
| Task Queue | Redis + Celery |
| Pipeline Orchestration | LangGraph |
| Story Generation | Claude API (Anthropic) |
| Image Generation | OpenAI gpt-image-1 |
| PDF Generation | WeasyPrint (Python) |
| Deployment | Vercel (frontend) + Railway (backend + Redis + Celery workers) |

## Architecture

```
Frontend (Next.js on Vercel)
    │
    │ REST API
    ▼
Backend (FastAPI on Railway)
    │
    ├── Auth / Users
    ├── Book Orders
    ├── Webhook Handlers
    │
    ▼
Celery Task Dispatch (Redis broker)
    │
    ▼
LangGraph Pipeline
    │
    ├── 1. Story Writer      → Claude API
    ├── 2. Story Editor       → Claude API
    ├── 3. Art Director       → Claude API (generates image prompts)
    ├── 4. Image Generator    → OpenAI gpt-image-1 (with kid photo reference)
    ├── 5. Art Critic         → Claude API (quality check, loops back if needed)
    └── 6. PDF Composer       → WeasyPrint
    │
    ├── PostgreSQL (Neon) — users, books, pages, status
    └── S3 — photos, generated images, PDFs
```

## User Flow

1. User signs up / logs in
2. Uploads 1 photo of their kid
3. Enters kid's name and age
4. Selects a moral (kindness, honesty, courage, sharing, empathy, etc.)
5. Clicks "Create My Book"
6. Backend dispatches Celery job → LangGraph pipeline runs
7. User sees progress indicator (story writing → illustrating → composing)
8. Book completes → user notified via email + in-app
9. User can view the book online (page viewer) or download PDF
10. (Later) User can order a physical printed copy

## LangGraph Pipeline

The book generation pipeline is orchestrated by LangGraph with 6 nodes:

### 1. Story Writer
- Input: kid's name, age, selected moral
- Uses Claude API to write a 15-20 page children's story
- Output: list of pages with story text

### 2. Story Editor
- Input: draft story
- Uses Claude API to review for age-appropriateness, moral clarity, coherence, and engagement
- Can request revisions (loops back to Story Writer, max 2 rounds)
- Output: finalized story text per page

### 3. Art Director
- Input: finalized story pages + kid's photo
- Uses Claude API to create detailed image generation prompts for each page
- Describes scene, character positioning, style consistency, lighting
- Output: image prompts per page

### 4. Image Generator
- Input: image prompts + kid's reference photo
- Uses OpenAI gpt-image-1 API with the kid's photo as reference
- Generates one photorealistic illustration per page
- Output: generated image URLs stored in S3

### 5. Art Critic
- Input: generated images + their prompts
- Uses Claude API (vision) to evaluate image quality, likeness consistency, and appropriateness
- Can reject images and loop back to Image Generator (max 3 retries per image)
- Output: approved image set

### 6. PDF Composer
- Input: finalized story text + approved images
- Uses WeasyPrint to compose a formatted children's book PDF
- Includes cover page, story pages (text + illustration), and back cover
- Output: PDF URL stored in S3

## Data Model

### users
- id (PK, UUID)
- email (unique)
- name
- password_hash
- created_at

### books
- id (PK, UUID)
- user_id (FK → users)
- kid_name
- kid_age
- moral (enum: kindness, honesty, courage, sharing, empathy, patience, gratitude, respect)
- status (enum: pending, generating, completed, failed)
- pdf_url (nullable)
- created_at

### book_pages
- id (PK, UUID)
- book_id (FK → books)
- page_number
- story_text
- image_prompt
- image_url
- created_at

### kid_photos
- id (PK, UUID)
- book_id (FK → books)
- storage_url
- created_at

## Error Handling

| Scenario | Handling |
|---|---|
| Image generation fails | Art Critic retries up to 3 times with modified prompt. After 3 failures, marks page as failed. |
| Story generation fails | Retry with backoff. After 3 failures, mark book as failed. |
| Photo upload invalid | Validate on frontend (file type, size < 10MB, min resolution). Backend re-validates. |
| NSFW/inappropriate content | OpenAI built-in filters + Claude-based story text check. |
| Pipeline partially completes | Store intermediate state in DB. User can retry from where it left off. |
| Long generation time | Show progress bar with estimated steps. Send email when complete. |

## MVP Scope (Phase 1)

- User auth (signup/login)
- Upload 1 photo + pick a moral + enter kid's name and age
- Generate 15-20 page book (story + illustrations)
- View book online (simple page viewer)
- Download as PDF
- Progress tracking during generation

## Future Phases

### Phase 2
- Print-on-demand integration (Lulu API)
- Book preview before full generation
- Multiple kids in one book
- Custom moral / story theme input
- Book history / library for returning users
- Public sharing link

### Phase 3
- Subscription model / monetization
- Gift a book
- Multiple language support
- Audio narration (TTS)
