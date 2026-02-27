import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-24 text-center">
      <h1 className="text-5xl font-bold tracking-tight">
        Turn your child into the
        <span className="text-primary"> hero of their own story</span>
      </h1>
      <p className="mx-auto mt-6 max-w-2xl text-xl text-muted-foreground">
        Upload a photo, pick a life lesson, and we will create a beautiful
        personalized children&apos;s book starring your kid — powered by AI.
      </p>
      <div className="mt-10 flex items-center justify-center gap-4">
        <Link href="/create">
          <Button size="lg" className="text-lg px-8">
            Create a Book
          </Button>
        </Link>
        <Link href="/signup">
          <Button size="lg" variant="outline" className="text-lg px-8">
            Sign Up Free
          </Button>
        </Link>
      </div>
      <div className="mt-16 grid gap-8 sm:grid-cols-3">
        <div>
          <div className="text-3xl">{"\uD83D\uDCF8"}</div>
          <h3 className="mt-2 font-semibold">Upload a Photo</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Just one photo of your child is all we need.
          </p>
        </div>
        <div>
          <div className="text-3xl">{"\uD83D\uDCA1"}</div>
          <h3 className="mt-2 font-semibold">Pick a Theme</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            Choose a theme for the story — morals, adventure, or educational.
          </p>
        </div>
        <div>
          <div className="text-3xl">{"\uD83D\uDCD6"}</div>
          <h3 className="mt-2 font-semibold">Get Your Book</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            AI creates a 15-20 page personalized storybook.
          </p>
        </div>
      </div>
    </div>
  );
}
