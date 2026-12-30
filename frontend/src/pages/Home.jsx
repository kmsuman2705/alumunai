import { Link } from 'react-router-dom';
import { useAuth } from '../auth.jsx';

const OFFICIALS = [
  ['District Collector', '#4338ca'],
  ['District Educational Officer (DEO)', '#0d9488'],
  ['Mandal Education Officer (MEO)', '#f59e0b'],
  ['Headmasters', '#e11d48'],
  ['Students & Alumni', '#0284c7'],
];

export default function Home() {
  const { user } = useAuth();
  return (
    <>
      <section className="hero">
        <span className="eyebrow">Andhra Pradesh · School Education</span>
        <h1>Dr. B R Ambedkar District Rural Schools - Student Alumni Portal</h1>
        <p>
          One trusted platform for district administration, schools and alumni — school profiles, alumni networks,
          events and transparent approvals, available to every district official and school community.
        </p>
        {user ? (
          <Link className="btn primary" to="/dashboard">Go to my dashboard</Link>
        ) : (
          <>
            <Link className="btn primary" to="/register">Register</Link>
            <Link className="btn" to="/login">Login</Link>
            <Link className="btn" to="/schools">Browse Schools</Link>
          </>
        )}
      </section>
      <div className="officials">
        <span className="label">Serving</span>
        {OFFICIALS.map(([name, color]) => (
          <span key={name} className="official-chip"><i style={{ background: color }} />{name}</span>
        ))}
      </div>
      <div className="cards">
        <div className="card feature"><div className="icon">🏫</div><h3>Schools</h3><p>School home pages, headmaster messages, staff directory and facilities.</p></div>
        <div className="card feature f2"><div className="icon">🤝</div><h3>Alumni network</h3><p>Find batch-mates, send privacy-controlled contact requests and attend get-togethers.</p></div>
        <div className="card feature f3"><div className="icon">📰</div><h3>News &amp; events</h3><p>News corner, donor recognition, student corner and event registration.</p></div>
        <div className="card feature f4"><div className="icon">✅</div><h3>Approval workflow</h3><p>Headmaster review followed by final approval from the Mandal Education Officer.</p></div>
      </div>
    </>
  );
}
