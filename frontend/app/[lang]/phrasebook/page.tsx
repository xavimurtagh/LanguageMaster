"use client";

import { useEffect, useState } from "react";
import NavLinks from "@/components/NavLinks";
import Phrasebook from "@/components/Phrasebook";
import { VariantGate } from "@/components/VariantChoice";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import type { Book } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

/** The phrasebook: free, without lessons, for whoever stands at a counter. */
export default function PhrasebookPage() {
  const lang = useCourse();
  const [book, setBook] = useState<Book | null>(null);
  const [failed, setFailed] = useState(false);
  const [turn, setTurn] = useState(0); // asks again after a choice
  useEffect(() => {
    let live = true;
    setBook(null);
    setFailed(false);
    api(`/api/phrasebook?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((b: Book) => {
        if (!live) return;
        rememberVariant(lang, b.variant);
        setBook(b);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [lang, turn]);
  const choosing = book !== null && book.variants.length > 0 && !book.variant_chosen;

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· phrasebook</span>
        </h1>
        <NavLinks />
      </header>
      <main className="page-narrow book">
        {failed && (
          <p className="error-text" role="alert">
            Couldn&apos;t load the phrasebook. Check your connection and reload the page.
          </p>
        )}
        {!book && !failed && <p className="muted">Loading…</p>}
        {book && book.sections.length === 0 && (
          <section className="calm-end">
            <h2>Not ready yet</h2>
            <p>The phrasebook opens once a native speaker has read every line.</p>
            <a className="button primary big-btn" href={coursePath(lang)}>
              Go to your next lesson
            </a>
          </section>
        )}
        {book && book.sections.length > 0 && choosing && (
          <VariantGate lang={lang} variants={book.variants} go="Open the phrasebook" onChosen={() => setTurn((n) => n + 1)} />
        )}
        {book && book.sections.length > 0 && !choosing && <Phrasebook book={book} lang={lang} />}
      </main>
    </>
  );
}
