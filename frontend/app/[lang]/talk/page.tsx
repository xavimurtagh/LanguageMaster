"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import HoldToTalk from "@/components/HoldToTalk";
import Icon from "@/components/Icon";
import NavLinks from "@/components/NavLinks";
import KaiAway from "@/components/KaiAway";
import RubyText from "@/components/RubyText";
import { AudioQueue } from "@/lib/audioQueue";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath, isCourse } from "@/lib/course";
import { useRomaji } from "@/lib/romaji";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";
import { wsUrl } from "@/lib/config";
import type {
  ChatMessage,
  Correction,
  Health,
  Profile,
  Scenario,
  ServerMessage,
  Timing,
  Topics,
  VocabItem,
} from "@/lib/types";
import { useRecorder } from "@/lib/useRecorder";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];

/** Topics are written to fit mid-sentence ("your job, studies..."); as a title they need a capital. */
const asTitle = (topic: string) => topic.charAt(0).toUpperCase() + topic.slice(1);

interface Progress {
  goals_met: number[];
  total: number;
  complete: boolean;
}

export default function ConversationPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const lang = useCourse();
  const [level, setLevel] = useState("A2");
  const [onboarded, setOnboarded] = useState<boolean | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [scenarioId, setScenarioId] = useState("");
  const [topic, setTopic] = useState<string | null>(null);
  const [activeScenario, setActiveScenario] = useState<Scenario | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [started, setStarted] = useState(false); // in a conversation, or still choosing one
  const [ready, setReady] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [corrections, setCorrections] = useState<Correction[]>([]);
  const [vocab, setVocab] = useState<VocabItem[]>([]);
  const [timing, setTiming] = useState<Timing | null>(null);
  const [suggestedLevel, setSuggestedLevel] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [showRomaji, setShowRomaji] = useRomaji();
  const { there: kaiThere, later: kaiLater } = useKai();
  const [draft, setDraft] = useState("");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [discussion, setDiscussion] = useState<{ id: number; title: string } | null>(null);
  const [topics, setTopics] = useState<Topics | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const audioRef = useRef<AudioQueue | null>(null);
  const logRef = useRef<HTMLDivElement>(null);

  const recorder = useRecorder((audio) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(audio);
  });

  function addSys(text: string) {
    setMessages((m) => [...m, { role: "sys", text }]);
  }

  useEffect(() => {
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    api(`/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setLoadError(`Can't reach the ${APP_NAME} server - check your connection and reload.`));
    const tz = -new Date().getTimezoneOffset();
    api(`/api/topics?tz=${tz}`)
      .then((r) => r.json())
      .then(setTopics)
      .catch(() => {});
    const textId = new URLSearchParams(window.location.search).get("text");
    if (textId) {
      api(`/api/reading/${textId}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((t) => {
          if (!t) return;
          // A text from another course can't be discussed here; open it in its own.
          if (t.language !== lang && isCourse(t.language)) {
            window.location.replace(coursePath(t.language, `/talk?text=${t.id}`));
            return;
          }
          setDiscussion({ id: t.id, title: t.title });
        })
        .catch(() => {});
    }
    return () => {
      wsRef.current?.close();
      audioRef.current?.clear();
    };
  }, [lang]);

  // The newest message stays in view.
  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages]);

  // Per-language profile (placement level) and scenario list.
  useEffect(() => {
    api(`/api/profile?lang=${lang}`)
      .then((r) => r.json())
      .then((p: Profile) => {
        setOnboarded(p.onboarded);
        if (p.onboarded) setLevel(p.level);
      })
      .catch(() => setOnboarded(null));
    api(`/api/scenarios?lang=${lang}`)
      .then((r) => r.json())
      .then((d) => setScenarios(d.scenarios))
      .catch(() => setScenarios([]));
  }, [lang]);

  const handleMessage = useCallback((msg: ServerMessage) => {
    switch (msg.type) {
      case "greeting":
      case "reply":
        // Both stream in as reply_delta first; the final message (with furigana)
        // replaces the streaming bubble.
        setMessages((m) => {
          const last = m[m.length - 1];
          const final: ChatMessage = { role: "buddy", text: msg.text, ruby: msg.ruby };
          if (last?.role === "buddy" && last.streaming) return [...m.slice(0, -1), final];
          return [...m, final];
        });
        break;
      case "ready":
        setReady(true);
        break;
      case "stt":
        setMessages((m) => [...m, { role: "me", text: msg.text }]);
        break;
      case "reply_delta":
        setMessages((m) => {
          const last = m[m.length - 1];
          if (last?.role === "buddy" && last.streaming) {
            return [...m.slice(0, -1), { ...last, text: last.text + msg.text }];
          }
          return [...m, { role: "buddy", text: msg.text, streaming: true }];
        });
        break;
      case "analysis":
        setCorrections((c) => [...msg.corrections, ...c]);
        setVocab((v) => [...msg.new_vocab, ...v]);
        setSuggestedLevel(msg.suggested_level);
        break;
      case "scenario_progress":
        setProgress((prev) => {
          if (msg.complete && !prev?.complete) {
            setMessages((m) => [
              ...m,
              { role: "sys", text: "Mission complete. Keep chatting, or end here and pick a new scene." },
            ]);
          }
          return msg;
        });
        break;
      case "timing":
        setTiming(msg);
        break;
      case "error":
        addSys(msg.message);
        break;
    }
  }, []);

  const connect = useCallback(
    (
      langChoice: string,
      levelChoice: string,
      scenarioChoice: string,
      opts: { textId?: number; topic?: string } = {},
    ) => {
      wsRef.current?.close();
      audioRef.current?.clear();
      audioRef.current = new AudioQueue();
      setStarted(true);
      setMessages([]);
      setCorrections([]);
      setVocab([]);
      setTiming(null);
      setReady(false);
      setSuggestedLevel(null);
      setProgress(null);
      setActiveScenario(scenarios.find((s) => s.id === scenarioChoice) ?? null);
      localStorage.setItem("lm_level", levelChoice);

      const params = new URLSearchParams({ lang: langChoice, level: levelChoice });
      if (scenarioChoice) params.set("scenario", scenarioChoice);
      if (opts.textId != null) params.set("text_id", String(opts.textId));
      if (opts.topic) params.set("topic", opts.topic);
      const ws = new WebSocket(wsUrl(`/ws?${params}`));
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;
      ws.onclose = () => {
        if (wsRef.current !== ws) return; // replaced by a newer conversation, or ended here
        setReady(false);
        addSys("The connection closed. End this chat and start again to carry on.");
      };
      ws.onmessage = (ev) => {
        if (ev.data instanceof ArrayBuffer) {
          audioRef.current?.enqueue(ev.data);
          return;
        }
        handleMessage(JSON.parse(ev.data) as ServerMessage);
      };
    },
    [handleMessage, scenarios],
  );

  function endChat() {
    const ws = wsRef.current;
    wsRef.current = null;
    ws?.close();
    audioRef.current?.clear();
    setStarted(false);
    setReady(false);
    setSuggestedLevel(null);
  }

  function begin(scenario: string, opts: { textId?: number; topic?: string } = {}) {
    setScenarioId(scenario);
    setTopic(opts.topic ?? null);
    connect(lang, level, scenario, opts);
  }

  function sendText() {
    const text = draft.trim();
    const ws = wsRef.current;
    if (!text || !ws || ws.readyState !== WebSocket.OPEN) return;
    setMessages((m) => [...m, { role: "me", text }]);
    ws.send(JSON.stringify({ type: "user_text", text }));
    setDraft("");
  }

  async function acceptSuggestedLevel() {
    if (!suggestedLevel) return;
    await api(`/api/profile/level`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, level: suggestedLevel, source: "suggestion" }),
    });
    setLevel(suggestedLevel);
    restartAt(suggestedLevel);
  }

  /** The same conversation again, at another level. */
  function restartAt(at: string) {
    connect(lang, at, scenarioId, topic ? { topic } : discussion && !scenarioId ? { textId: discussion.id } : {});
  }

  const isJa = lang === "ja";
  const aboveLevel = (s: Scenario) => LEVELS.indexOf(s.min_level) > LEVELS.indexOf(level);

  return (
    <>
      {health?.mode === "mock" && (
        <div className="mode-banner">
          Mock mode: canned replies and beep audio. See the README to connect real
          models (Ollama + Whisper + Kokoro).
        </div>
      )}
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· talk</span>
        </h1>
        <NavLinks />
      </header>

      {!started && kaiThere === false ? (
        <main className="page-narrow">
          <KaiAway lang={lang} what="Talking needs Kai to answer you." later={kaiLater} />
        </main>
      ) : !started ? (
        <main className="page-narrow talk-setup">
          {loadError && (
            <p className="error-text" role="alert">
              {loadError}
            </p>
          )}
          <section className="up-next" aria-labelledby="talk-title">
            <span className="label">{discussion ? "You read this" : topics ? "Today's topic" : "Conversation"}</span>
            <h2 id="talk-title">{discussion?.title ?? (topics ? asTitle(topics.daily) : "Talk with Kai")}</h2>
            <p>
              Kai is your language partner and talks at your level. Say it however you can: corrections come after, not
              in the middle. Kai isn&apos;t a real person, so there&apos;s nobody to feel shy in front of.
            </p>
            {discussion ? (
              <button className="primary up-next-go" onClick={() => begin("", { textId: discussion.id })}>
                Talk about it
              </button>
            ) : (
              <button className="primary up-next-go" onClick={() => begin("", topics ? { topic: topics.daily } : {})}>
                Start talking
              </button>
            )}
            {discussion ? (
              <button
                className="linklike"
                onClick={() => {
                  setDiscussion(null);
                  history.replaceState(null, "", coursePath(lang, "/talk"));
                }}
              >
                Something else instead
              </button>
            ) : (
              topics && (
                <button className="linklike" onClick={() => begin("")}>
                  No topic, just chat
                </button>
              )
            )}
          </section>

          <div className="talk-level">
            <label htmlFor="talk-level">Kai&apos;s level</label>
            <select id="talk-level" value={level} onChange={(e) => setLevel(e.target.value)}>
              {(health?.levels ?? LEVELS).map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
            {onboarded === false && (
              <span className="muted">
                Not sure? <a href={coursePath(lang, "/onboarding")}>Find your level</a> (4 min)
              </span>
            )}
          </div>

          {scenarios.length > 0 && (
            <section aria-labelledby="scenes-title">
              <h2 id="scenes-title" className="label">
                Or play a scene
              </h2>
              <ul className="scene-list">
                {scenarios.map((sc) => (
                  <li key={sc.id}>
                    <button onClick={() => begin(sc.id)}>
                      <b>{sc.title}</b>
                      <span>{sc.goals[0]}</span>
                      {aboveLevel(sc) && <small>A stretch: best from {sc.min_level}</small>}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </main>
      ) : (
        <main className="layout talk-layout">
          <section className="chat" aria-label="Conversation">
            <div className="chat-head">
              <h2>{activeScenario?.title ?? (topic ? asTitle(topic) : (discussion?.title ?? "Free chat"))}</h2>
              <button onClick={endChat}>End</button>
            </div>

            {suggestedLevel && (
              <div className="suggestion" role="status">
                <span>
                  {suggestedLevel} might suit you better than {level}.
                </span>
                <button onClick={acceptSuggestedLevel}>Start again at {suggestedLevel}</button>
                <button className="linklike" onClick={() => setSuggestedLevel(null)}>
                  Not now
                </button>
              </div>
            )}

            {activeScenario && (
              <details className="mission" open>
                <summary>
                  Your mission
                  <span>
                    {progress?.goals_met.length ?? 0} of {activeScenario.goals.length}
                  </span>
                </summary>
                <p className="muted">
                  {activeScenario.setting} You are {activeScenario.learner_role}.
                </p>
                <ul>
                  {activeScenario.goals.map((g, i) => {
                    const met = progress?.goals_met.includes(i) ?? false;
                    return (
                      <li key={i} className={met ? "done" : undefined}>
                        <span className="mission-box" aria-hidden="true">
                          {met && <Icon name="check" size={14} />}
                        </span>
                        {g}
                        {met && <span className="sr-only"> (done)</span>}
                      </li>
                    );
                  })}
                </ul>
              </details>
            )}

            <div className="log" ref={logRef} aria-live="polite">
              {messages.length === 0 && <div className="msg sys">Kai is getting ready…</div>}
              {messages.map((m, i) => (
                <div key={i} className={`msg ${m.role}`} lang={m.role === "sys" ? undefined : lang}>
                  <RubyText text={m.text} ruby={m.ruby} showFurigana={showFurigana} showRomaji={!!showRomaji} />
                  {m.role === "buddy" && !m.streaming && m.text.length <= 200 && (
                    <a
                      className="practise-link"
                      lang="en"
                      href={coursePath(lang, `/speak?text=${encodeURIComponent(m.text)}`)}
                    >
                      Practise saying this
                    </a>
                  )}
                </div>
              ))}
            </div>

            <div className="talk-controls">
              <HoldToTalk recorder={recorder} disabled={!ready} label="Tap and talk" />
              {recorder.error && (
                <p className="error-text" role="alert">
                  {recorder.error}
                </p>
              )}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  sendText();
                }}
              >
                <input
                  type="text"
                  aria-label="Type to Kai"
                  placeholder="…or type"
                  lang={lang}
                  value={draft}
                  disabled={!ready}
                  onChange={(e) => setDraft(e.target.value)}
                />
                <button type="submit" disabled={!ready || !draft.trim()}>
                  Send
                </button>
              </form>
              {isJa && (
                <div className="toggles">
                  <label>
                    <input type="checkbox" checked={showFurigana} onChange={(e) => setShowFurigana(e.target.checked)} />
                    Furigana
                  </label>
                  <label>
                    <input type="checkbox" checked={!!showRomaji} onChange={(e) => setShowRomaji(e.target.checked)} />
                    Romaji
                  </label>
                </div>
              )}
              {/* For whoever runs the server; learners never see mock mode. */}
              {health?.mode === "mock" && timing?.total_ms != null && (
                <div className="timing">
                  {timing.stt_ms != null && `STT ${timing.stt_ms} ms · `}first token {timing.first_token_ms} ms · first
                  audio {timing.first_audio_ms ?? "–"} ms · total {timing.total_ms} ms
                </div>
              )}
            </div>
          </section>

          <aside>
            <div className="side-box">
              <h2>Say it better</h2>
              {corrections.length === 0 ? (
                <p className="muted">Corrections collect here while you talk.</p>
              ) : (
                <ul className="corrections">
                  {corrections.map((c, i) => (
                    <li key={i}>
                      <span className="corr-original" lang={lang}>
                        {c.original}
                      </span>
                      <span className="corr-fixed" lang={lang}>
                        {c.corrected}
                      </span>
                      <span className="corr-why">{c.explanation}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {vocab.length > 0 && (
              <div className="side-box">
                <h2>Added to your cards</h2>
                <ul className="word-list">
                  {vocab.map((v, i) => (
                    <li key={i}>
                      <b lang={lang}>
                        {v.term}
                        {v.reading ? ` (${v.reading})` : ""}
                      </b>{" "}
                      {v.meaning_en}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </aside>
        </main>
      )}
    </>
  );
}
