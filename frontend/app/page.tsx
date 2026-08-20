"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import RubyText from "@/components/RubyText";
import { AudioQueue } from "@/lib/audioQueue";
import { BACKEND_URL, wsUrl } from "@/lib/config";
import type {
  ChatMessage,
  Correction,
  Health,
  ServerMessage,
  Timing,
  VocabItem,
} from "@/lib/types";

const USER = "default";

export default function ConversationPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [lang, setLang] = useState("es");
  const [level, setLevel] = useState("A2");
  const [connected, setConnected] = useState(false);
  const [ready, setReady] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [corrections, setCorrections] = useState<Correction[]>([]);
  const [vocab, setVocab] = useState<VocabItem[]>([]);
  const [timing, setTiming] = useState<Timing | null>(null);
  const [suggestedLevel, setSuggestedLevel] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [showRomaji, setShowRomaji] = useState(false);
  const [recording, setRecording] = useState(false);
  const [draft, setDraft] = useState("");

  const wsRef = useRef<WebSocket | null>(null);
  const audioRef = useRef<AudioQueue | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);

  useEffect(() => {
    setLang(localStorage.getItem("lm_lang") ?? "es");
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    fetch(`${BACKEND_URL}/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() =>
        addSys(`Backend unreachable at ${BACKEND_URL} - is uvicorn running?`),
      );
    return () => wsRef.current?.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function addSys(text: string) {
    setMessages((m) => [...m, { role: "sys", text }]);
  }

  const handleMessage = useCallback((msg: ServerMessage) => {
    switch (msg.type) {
      case "greeting":
        setMessages((m) => [
          ...m,
          { role: "buddy", text: msg.text, ruby: msg.ruby },
        ]);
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
            return [
              ...m.slice(0, -1),
              { ...last, text: last.text + msg.text },
            ];
          }
          return [...m, { role: "buddy", text: msg.text, streaming: true }];
        });
        break;
      case "reply":
        setMessages((m) => {
          const last = m[m.length - 1];
          if (last?.role === "buddy" && last.streaming) {
            return [
              ...m.slice(0, -1),
              { role: "buddy", text: msg.text, ruby: msg.ruby },
            ];
          }
          return [...m, { role: "buddy", text: msg.text, ruby: msg.ruby }];
        });
        break;
      case "analysis":
        setCorrections((c) => [...msg.corrections, ...c]);
        setVocab((v) => [...msg.new_vocab, ...v]);
        setSuggestedLevel(msg.suggested_level);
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
    (langChoice: string, levelChoice: string) => {
      wsRef.current?.close();
      audioRef.current?.clear();
      audioRef.current = new AudioQueue();
      setMessages([]);
      setReady(false);
      setSuggestedLevel(null);
      localStorage.setItem("lm_lang", langChoice);
      localStorage.setItem("lm_level", levelChoice);

      const ws = new WebSocket(
        wsUrl(`/ws?lang=${langChoice}&level=${levelChoice}&user=${USER}`),
      );
      ws.binaryType = "arraybuffer";
      ws.onopen = () => {
        setConnected(true);
        addSys(`Connected - ${langChoice} at ${levelChoice}`);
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
    [handleMessage],
  );

  function sendText() {
    const text = draft.trim();
    const ws = wsRef.current;
    if (!text || !ws || ws.readyState !== WebSocket.OPEN) return;
    setMessages((m) => [...m, { role: "me", text }]);
    ws.send(JSON.stringify({ type: "user_text", text }));
    setDraft("");
  }

  async function startRecording() {
    if (recording) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: Blob[] = [];
      const recorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks, { type: "audio/webm" });
        const ws = wsRef.current;
        if (blob.size > 1000 && ws && ws.readyState === WebSocket.OPEN) {
          ws.send(await blob.arrayBuffer());
        }
      };
      recorder.start();
      recorderRef.current = recorder;
      setRecording(true);
    } catch {
      addSys("Microphone unavailable - check browser permissions.");
    }
  }

  function stopRecording() {
    const recorder = recorderRef.current;
    if (recorder && recorder.state !== "inactive") recorder.stop();
    setRecording(false);
  }

  async function acceptSuggestedLevel() {
    if (!suggestedLevel) return;
    await fetch(`${BACKEND_URL}/api/profile/level`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user: USER, lang, level: suggestedLevel }),
    });
    setLevel(suggestedLevel);
    connect(lang, suggestedLevel);
  }

  const isJa = lang === "ja";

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
          {(health?.levels ?? ["A1", "A2", "B1", "B2", "C1"]).map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
        <button className="primary" onClick={() => connect(lang, level)}>
          {connected ? "Restart" : "Start"}
        </button>
        <a href="/review">Review deck →</a>
      </header>

      {suggestedLevel && (
        <div className="suggestion-banner">
          <span>
            Kai thinks {suggestedLevel} would fit you better than {level}.
          </span>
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
              <div className="msg sys">
                Pick a language and level, then press Start.
              </div>
            )}
            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>
                <RubyText
                  text={m.text}
                  ruby={m.ruby}
                  showFurigana={showFurigana}
                  showRomaji={showRomaji}
                />
              </div>
            ))}
          </div>
          <div className="controls">
            <button
              className={recording ? "talk-recording" : ""}
              disabled={!ready}
              onPointerDown={(e) => {
                e.preventDefault();
                startRecording();
              }}
              onPointerUp={stopRecording}
              onPointerLeave={stopRecording}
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
