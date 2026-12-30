import { api, errorText } from "@/lib/api";
import type { CourseCode } from "@/lib/course";
import type { Goal, GoalId } from "@/lib/types";

/** Why someone learns, as asked, and how the page then speaks of it. */
export const GOALS: { id: GoalId; label: string; about: string; title: string }[] = [
  { id: "travel", label: "A trip", about: "hotels, food, finding your way", title: "For your trip" },
  { id: "family", label: "Family or a partner", about: "meeting them, talking at the table", title: "For you and your people" },
  { id: "work", label: "Work", about: "colleagues, meetings, small talk", title: "For work" },
  { id: "media", label: "Shows and music", about: "following a story, going to a concert", title: "For shows and music" },
  { id: "fun", label: "Just curious", about: "a bit of everything", title: "" },
];

/** Saves it; gives back what the course does about it. Throws in words fit to show. */
export async function saveGoal(lang: CourseCode, goal: GoalId): Promise<Goal> {
  let resp: Response;
  try {
    resp = await api("/api/learn/goal", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, goal }),
    });
  } catch {
    throw new Error("Couldn't save. Check your connection, then try again.");
  }
  if (!resp.ok) throw new Error(await errorText(resp));
  return resp.json();
}
