"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import NavLinks from "@/components/NavLinks";
import RubyText from "@/components/RubyText";
import { AudioQueue } from "@/lib/audioQueue";
import { BACKEND_URL, wsUrl } from "@/lib/config";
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

const USER = "default";
const LEVELS = ["A1", "A2", "B1", "B2", "C1"];

interface Progress {
  goals_met: number[];
  total: number;
  complete: boolean;
}

export default function ConversationPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [lang, setLang] = useState("es");
  const [level, setLevel] = useState("A2");
  const [onboarded, setOnboarded] = useState<boolean | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [scenarioId, setScenarioId] = useState("");
  const [activeScenario, setActiveScenario] = useState<Scenario | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [connected, setConnected] = useState(false);
  const [ready, setReady] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [corrections, setCorrections] = useState<Correction[]>([]);
  const [vocab, setVocab] = useState<VocabItem[]>([]);
  const [timing, setTiming] = useState<Timing | null>(null);
  const [suggestedLevel, setSuggestedLevel] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [showRomaji, setShowRomaji] = useState(false);
  const [draft, setDraft] = useState("");
  const [discussion, setDiscussion] = useState<{ id: number; title: string } | null>(null);
  const [topics, setTopics] = useState<Topics | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const audioRef = useRef<AudioQueue | null>(null);

  const recorder = useRecorder((audio) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(audio);
  });

  function addSys(text: string) {
    setMessages((m) => [...m, { role: "sys", text }]);
  }

  useEffect(() => {
    setLang(localStorage.getItem("lm_lang") ?? "es");
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    fetch(`${BACKEND_URL}/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => addSys(`Backend unreachable at ${BACKEND_URL} - is uvicorn running?`));
    const tz = -new Date().getTimezoneOffset();
    fetch(`${BACKEND_URL}/api/topics?user=${USER}&tz=${tz}`)
      .then((r) => r.json())
      .then(setTopics)
      .catch(() => {});
    const textId = new URLSearchParams(window.location.search).get("text");
    if (textId) {
      fetch(`${BACKEND_URL}/api/reading/${textId}?user=${USER}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((t) => {
          if (!t) return;
          setDiscussion({ id: t.id, title: t.title });
          setLang(t.language);
        })
        .catch(() => {});
    }
    return () => wsRef.current?.close();
  }, []);

  // Per-language profile (placement level) and scenario list.
  useEffect(() => {
    fetch(`${BACKEND_URL}/api/profile?user=${USER}&lang=${lang}`)
      .then((r) => r.json())
      .then((p: Profile) => {
        setOnboarded(p.onboarded);
        if (p.onboarded) setLevel(p.level);
      })
      .catch(() => setOnboarded(null));
    fetch(`${BACKEND_URL}/api/scenarios?lang=${lang}`)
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
              { role: "sys", text: "🎉 Mission complete! Keep chatting or pick a new scene." },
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
      setMessages([]);
      setReady(false);
      setSuggestedLevel(null);
      setProgress(null);
      setActiveScenario(scenarios.find((s) => s.id === scenarioChoice) ?? null);
      localStorage.setItem("lm_lang", langChoice);
      localStorage.setItem("lm_level", levelChoice);

      const params = new URLSearchParams({ lang: langChoice, level: levelChoice, user: USER });
      if (scenarioChoice) params.set("scenario", scenarioChoice);
      if (opts.textId != null) params.set("text_id", String(opts.textId));
      if (opts.topic) params.set("topic", opts.topic);
      const ws = new WebSocket(wsUrl(`/ws?${params}`));
      ws.binaryType = "arraybuffer";
      ws.onopen = () => {
        setConnected(true);
        const mode = scenarioChoice
          ? ` - roleplay: ${scenarioChoice}`
          : opts.textId != null
            ? " - discussing what you read"
            : opts.topic
              ? ` - topic: ${opts.topic}`
              : " - free chat";
        addSys(`Connected - ${langChoice} at ${levelChoice}${mode}`);
      };
      ws.onclose = () => {
        setConnected(false);
        setReady(false);
      };
      ws.onmessage = (ev) => {
        if (ev.data instanceof ArrayBuffer) {
          audioRef.current?.enqueue(ev.data);
          return;
        }
        handleMessage(JSON.parse(ev.data) as ServerMessage);
      };
      wsRef.current = ws;
    },
    [handleMessage, scenarios],
  );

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
    await fetch(`${BACKEND_URL}/api/profile/level`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user: USER, lang, level: suggestedLevel, source: "suggestion" }),
    });
    setLevel(suggestedLevel);
    connect(lang, suggestedLevel, scenarioId, discussionOpts());
  }

  function discussionOpts() {
    return discussion && !scenarioId ? { textId: discussion.id } : {};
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
          LanguageMaster <span>· talk to Kai</span>
        </h1>
        <select value={lang} onChange={(e) => setLang(e.target.value)}>
          {Object.entries(health?.languages ?? { es: "Spanish", ja: "Japanese" }).map(
            ([code, name]) => (
              <option key={code} value={code}>
                {name}
              </option>
            ),
          )}
        </select>
        <select value={level} onChange={(e) => setLevel(e.target.value)}>
          {(health?.levels ?? LEVELS).map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
        <select value={scenarioId} onChange={(e) => setScenarioId(e.target.value)}>
          <option value="">💬 Free chat</option>
          {scenarios.map((s) => (
            <option key={s.id} value={s.id}>
              {s.emoji} {s.title}
              {aboveLevel(s) ? ` (stretch: ${s.min_level}+)` : ""}
            </option>
          ))}
        </select>
        <button
          className="primary"
          onClick={() => connect(lang, level, scenarioId, discussionOpts())}
        >
          {connected ? "Restart" : "Start"}
        </button>
        <NavLinks />
      </header>

      {discussion && (
        <div className="suggestion-banner">
          <span>
            📖 Talking about <b>{discussion.title}</b>
            {scenarioId && " (pick “Free chat” to discuss it)"}
          </span>
          <button
            onClick={() => {
              setDiscussion(null);
              history.replaceState(null, "", "/");
            }}
          >
            Back to free chat
          </button>
        </div>
      )}

      {suggestedLevel && (
        <div className="suggestion-banner">
          <span>Kai thinks {suggestedLevel} would fit you better than {level}.</span>
          <button className="primary" onClick={acceptSuggestedLevel}>
            Switch to {suggestedLevel}
          </button>
          <button onClick={() => setSuggestedLevel(null)}>Not now</button>
        </div>
      )}

      <main className="layout">
        <section className="chat">
          <div className="log">
            {messages.length === 0 && (
              <>
                {onboarded === false && (
                  <div className="placement-card">
                    New to {health?.languages[lang] ?? "this language"}? Take the{" "}
                    <a href="/onboarding">2-minute placement check</a> so Kai starts at
                    the right level and knows what you like to talk about.
                  </div>
                )}
                {topics && !discussion && (
                  <div className="topic-card">
                    <div className="muted">Today&apos;s conversation topic</div>
                    <div className="topic-name">{topics.daily}</div>
                    <button
                      className="primary"
                      onClick={() => {
                        setScenarioId("");
                        connect(lang, level, "", { topic: topics.daily });
                      }}
                    >
                      Talk about it
                    </button>
                  </div>
                )}
                <div className="msg sys">
                  {discussion
                    ? "Press Start to talk with Kai about what you read."
                    : "…or pick free chat or a roleplay scene, then press Start."}
                </div>
              </>
            )}
            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>
                <RubyText
                  text={m.text}
                  ruby={m.ruby}
                  showFurigana={showFurigana}
                  showRomaji={showRomaji}
                />
                {m.role === "buddy" && !m.streaming && m.text.length <= 200 && (
                  <a className="practise-link" href={`/speak?text=${encodeURIComponent(m.text)}`}>
                    🎯 Practise saying this
                  </a>
                )}
              </div>
            ))}
          </div>
          <div className="controls">
            <button
              className={recorder.recording ? "talk-recording" : ""}
              disabled={!ready}
              onPointerDown={(e) => {
                e.preventDefault();
                recorder.start();
              }}
              onPointerUp={recorder.stop}
              onPointerLeave={recorder.stop}
              title="Hold to talk"
            >
              🎙 Hold to talk
            </button>
            <input
              type="text"
              placeholder="…or type here"
              value={draft}
              disabled={!ready}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") sendText();
              }}
            />
            <button disabled={!ready} onClick={sendText}>
              Send
            </button>
          </div>
          {recorder.error && <div className="timing">{recorder.error}</div>}
          <div className="timing">
            {timing?.total_ms != null && (
              <>
                ⚡ {timing.stt_ms != null && `STT ${timing.stt_ms}ms · `}
                first token {timing.first_token_ms}ms · first audio{" "}
                {timing.first_audio_ms ?? "–"}ms · total {timing.total_ms}ms
              </>
            )}
          </div>
        </section>

        <aside>
          {activeScenario && (
            <div className="side-box mission">
              <h2>
                {activeScenario.emoji} Your mission
              </h2>
              <div className="scene">
                {activeScenario.setting} You are {activeScenario.learner_role}.
              </div>
              <ul>
                {activeScenario.goals.map((g, i) => {
                  const done = progress?.goals_met.includes(i);
                  return (
                    <li key={i} className={done ? "done" : ""}>
                      {done ? "✅" : "⬜"} {g}
                    </li>
                  );
                })}
              </ul>
              {progress?.complete && (
                <div className="mission-complete">Mission complete! 🎉</div>
              )}
            </div>
          )}
          {isJa && (
            <div className="side-box toggles">
              <label>
                <input
                  type="checkbox"
                  checked={showFurigana}
                  onChange={(e) => setShowFurigana(e.target.checked)}
                />
                Furigana
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={showRomaji}
                  onChange={(e) => setShowRomaji(e.target.checked)}
                />
                Romaji
              </label>
            </div>
          )}
          <div className="side-box">
            <h2>Corrections</h2>
            <ul>
              {corrections.map((c, i) => (
                <li key={i}>
                  <span className="corr-original">{c.original}</span> →{" "}
                  <span className="corr-fixed">{c.corrected}</span>
                  <br />
                  <span className="corr-why">{c.explanation}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="side-box">
            <h2>New vocab → your deck</h2>
            <ul>
              {vocab.map((v, i) => (
                <li key={i}>
                  {v.term}
                  {v.reading ? ` (${v.reading})` : ""} — {v.meaning_en}
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </main>
    </>
  );
}
