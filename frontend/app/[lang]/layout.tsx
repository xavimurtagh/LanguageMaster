import { notFound } from "next/navigation";
import { SendLater } from "@/components/Offline";
import RememberCourse from "@/components/RememberCourse";
import { COURSE_CODES, isCourse } from "@/lib/course";

// One static copy of every course page per language; any other code is a 404.
export const dynamicParams = false;

export function generateStaticParams() {
  return COURSE_CODES.map((lang) => ({ lang }));
}

export default async function CourseLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ lang: string }>;
}) {
  const { lang } = await params;
  if (!isCourse(lang)) notFound();
  return (
    <div className="course" data-course={lang}>
      <RememberCourse lang={lang} />
      <SendLater />
      {children}
    </div>
  );
}
