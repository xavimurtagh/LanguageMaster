/** The picture of a number (the numeral and that many dots, in rows) or of a time (a clock face, with the sun
 * or the moon if it says which part of the day). `pic` is written in the course: "12", "350", "2:30", "7:00 morning",
 * or "?" for a clock without hands. What it shows is always written beside it too, so it is hidden from screen
 * readers, unless it stands alone (`label`). */
export default function Figure({ pic, size = "m", label }: { pic: string; size?: "s" | "m" | "l"; label?: string }) {
  const [time, part] = pic.split(" ");
  const clock = pic === "?" || pic.includes(":");
  return (
    <span className={`figure ${size}`} {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}>
      {clock ? <Clock time={time} /> : Number(pic) > 100 ? <Blocks n={Number(pic)} /> : <Dots n={Number(pic)} />}
      {pic !== "?" && (
        <span className="figure-says">
          {part && <Sky part={part} />}
          {clock ? time : Number(pic).toLocaleString("en")}
        </span>
      )}
    </span>
  );
}

/** Five in a row up to ten, then ten in a row: 20 is two full rows, 100 the full square. */
function Dots({ n }: { n: number }) {
  const wide = n > 10 ? 10 : 5;
  const step = 100 / wide;
  const rows = Math.ceil(n / wide);
  const across = n < wide ? n * step : wide === 10 ? 104 : 100; // ten in a row has a gap in the middle
  return (
    <svg className="figure-dots" viewBox={`0 0 ${across} ${rows * step}`} style={{ width: `calc(var(--fig) * ${across / 100})` }}>
      {Array.from({ length: n }, (_, i) => {
        const at = i % wide;
        return <circle key={i} cx={(at + 0.5) * step + (wide === 10 && at > 4 ? 4 : 0)} cy={(Math.floor(i / wide) + 0.5) * step} r={step * 0.38} />;
      })}
    </svg>
  );
}

/** A square is a hundred and a bar is ten: 350 is three squares and five bars. Ten squares in a row from 1,000 on. */
function Blocks({ n }: { n: number }) {
  const squares = Math.floor(n / 100);
  const bars = (n % 100) / 10;
  const wide = squares >= 10 ? (squares > 10 ? 10 : 5) : Math.min(squares, 5);
  const rows = Math.ceil(squares / wide);
  const across = wide * 24 + (bars ? 4 + bars * 6 : 0);
  return (
    <svg className="figure-dots" viewBox={`0 0 ${across} ${rows * 24}`} style={{ width: `calc(var(--fig) * ${Math.min(1.3, across / 100)})` }}>
      {Array.from({ length: squares }, (_, i) => (
        <rect key={i} x={(i % wide) * 24 + 1} y={Math.floor(i / wide) * 24 + 1} width="22" height="22" rx="2" />
      ))}
      {Array.from({ length: bars }, (_, i) => (
        <rect key={`b${i}`} x={wide * 24 + 4 + i * 6} y="1" width="4" height="22" rx="1" />
      ))}
    </svg>
  );
}

const point = (turn: number, r: number) => [50 + r * Math.sin(2 * Math.PI * turn), 50 - r * Math.cos(2 * Math.PI * turn)];

function Clock({ time }: { time: string }) {
  const [h, m] = time === "?" ? [0, 0] : time.split(":").map(Number);
  const past = m / 60;
  const [px, py] = point(past, 40);
  const [hx, hy] = point((h + past) / 12, 21);
  const [mx, my] = point(past, 32);
  return (
    <svg className="figure-clock" viewBox="0 0 100 100">
      <circle className="face" cx="50" cy="50" r="46" />
      {/* The part of the hour gone by: what "and a half" and "and a quarter" are. */}
      {m > 0 && <path className="past" d={`M50 50 V10 A40 40 0 ${past > 0.5 ? 1 : 0} 1 ${px} ${py} Z`} />}
      {Array.from({ length: 12 }, (_, i) => {
        const [x, y] = point((i + 1) / 12, 37.5);
        return (
          <text key={i} x={x} y={y} dominantBaseline="central" textAnchor="middle">
            {i + 1}
          </text>
        );
      })}
      {time === "?" ? (
        <text className="ask" x="50" y="52" dominantBaseline="central" textAnchor="middle">
          ?
        </text>
      ) : (
        <>
          <line className="hour" x1="50" y1="50" x2={hx} y2={hy} />
          <line className="minute" x1="50" y1="50" x2={mx} y2={my} />
          <circle className="pin" cx="50" cy="50" r="3.5" />
        </>
      )}
    </svg>
  );
}

/** Coming up, high in the sky, or gone. */
function Sky({ part }: { part: string }) {
  return (
    <svg className="figure-sky" viewBox="0 0 24 24">
      {part === "night" ? (
        <path className="moon" d="M15 3a9 9 0 1 0 6 13A8 8 0 0 1 15 3Z" />
      ) : part === "morning" ? (
        <>
          <path className="sun" d="M6 18a6 6 0 0 1 12 0Z" />
          <path className="ray" d="M2 18h20M12 4v4M4 9l2.5 2.5M20 9l-2.5 2.5" />
        </>
      ) : (
        <>
          <circle className="sun" cx="12" cy="12" r="5" />
          <path className="ray" d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M5 5l1.7 1.7M17.3 17.3L19 19M19 5l-1.7 1.7M6.7 17.3L5 19" />
        </>
      )}
    </svg>
  );
}
