import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import GoogleSignIn from '../components/GoogleSignIn.jsx';
import SchoolPicker from '../components/SchoolPicker.jsx';
import { Alert } from '../components/ui.jsx';

const CLASSES = ['1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th', '10th', '11th (Intermediate 1st year)', '12th (Intermediate 2nd year)'];
const blank = (v) => (typeof v === 'string' ? v.trim() : v) || null;

/** Name and e-mail from the Google ID token, for display only. The server verifies the token and uses its own copy. */
function googleProfile(credential) {
  try {
    const b64 = credential.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const p = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))));
    return { email: p.email || '', first_name: p.given_name || '', last_name: p.family_name || '' };
  } catch {
    return null;
  }
}

export default function Register() {
  const location = useLocation();
  const navigate = useNavigate();
  const { setUser } = useAuth();
  const [googleCredential, setGoogleCredential] = useState(location.state?.credential || null);
  const [form, setForm] = useState({
    email: '', password: '', first_name: '', last_name: '', phone: '', role: 'STUDENT',
    class_studied: '', batch_year: '', occupation: '', company: '', contact_email: '', connect_reason: '',
  });
  const [schoolId, setSchoolId] = useState(null);
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    const details = {
      phone: form.phone.trim(), class_studied: form.class_studied, batch_year: Number(form.batch_year),
      occupation: blank(form.occupation), company: blank(form.company),
      contact_email: blank(form.contact_email), connect_reason: blank(form.connect_reason),
    };
    try {
      if (googleCredential) {
        const u = await api('/auth/google', {
          method: 'POST',
          body: { credential: googleCredential, school_id: schoolId, role: form.role, ...details },
        });
        if (u.status === 'APPROVED') {
          setUser(u);
          navigate('/dashboard');
          return;
        }
      } else {
        await api('/auth/register', {
          method: 'POST',
          body: {
            email: form.email, password: form.password, first_name: form.first_name, last_name: form.last_name,
            role: form.role, school_id: schoolId, ...details,
          },
        });
      }
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const google = async (credential) => {
    setError('');
    try {
      const u = await api('/auth/google', { method: 'POST', body: { credential } });
      setUser(u);
      navigate('/dashboard');
    } catch (err) {
      if (err.status === 409 && err.detail === 'REGISTRATION_REQUIRED') setGoogleCredential(credential);
      else setError(err.message);
    }
  };

  if (done) {
    return (
      <div className="card auth-box">
        <h1>Registration submitted</h1>
        <Alert type="success">
          Your registration is pending. Your headmaster will review it first, then the MEO gives final approval
          (usually 1–3 business days). You can log in once it is approved.
        </Alert>
        <Link className="btn" to="/login">Back to login</Link>
      </div>
    );
  }

  return (
    <div className="card auth-box" style={{ maxWidth: 640 }}>
      <h1>Register</h1>
      {googleCredential && <Alert type="info">Google account verified. Choose your school to finish registering.</Alert>}
      <Alert>{error}</Alert>
      <form className="form" onSubmit={submit}>
        <SchoolPicker schoolId={schoolId} onChange={setSchoolId} required />
        <label className="lbl">I am a</label>
        <select value={form.role} onChange={set('role')}>
          <option value="STUDENT">Student</option>
          <option value="ALUMNI">Alumnus / Alumna</option>
        </select>
        {googleCredential && googleProfile(googleCredential) && (
          <>
            <div className="grid2">
              <div><label className="lbl">First name</label><input readOnly value={googleProfile(googleCredential).first_name} /></div>
              <div><label className="lbl">Last name</label><input readOnly value={googleProfile(googleCredential).last_name} /></div>
            </div>
            <label className="lbl">Email</label>
            <input type="email" readOnly value={googleProfile(googleCredential).email} />
          </>
        )}
        {!googleCredential && (
          <>
            <div className="grid2">
              <div><label className="lbl">First name *</label><input required value={form.first_name} onChange={set('first_name')} /></div>
              <div><label className="lbl">Last name</label><input value={form.last_name} onChange={set('last_name')} /></div>
            </div>
            <label className="lbl">Email *</label>
            <input type="email" required autoComplete="username" value={form.email} onChange={set('email')} />
            <label className="lbl">Password * <small className="muted">(min 8 characters, letters and digits)</small></label>
            <input type="password" required minLength={8} autoComplete="new-password" value={form.password} onChange={set('password')} />
          </>
        )}
        <label className="lbl">Contact number *</label>
        <input type="tel" required pattern="[0-9+ \(\)\-]{7,20}" title="7–20 digits; + ( ) - and spaces allowed"
               value={form.phone} onChange={set('phone')} />
        <div className="panel">
          <h3>Your batch details</h3>
          <div className="grid2">
            <div>
              <label className="lbl">Last class studied in this school *</label>
              <select required value={form.class_studied} onChange={set('class_studied')}>
                <option value="">Select class</option>
                {CLASSES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="lbl">Year passed out *</label>
              <input type="number" required min="1950" max={new Date().getFullYear() + 1} placeholder="e.g. 2015"
                     value={form.batch_year} onChange={set('batch_year')} />
            </div>
          </div>
          <label className="lbl">What are you doing currently? <small className="muted">(optional)</small></label>
          <input maxLength={150} placeholder="e.g. Studying B.Sc, Software engineer, Farmer" value={form.occupation} onChange={set('occupation')} />
          <label className="lbl">Where are you working / studying? <small className="muted">(optional)</small></label>
          <input maxLength={150} value={form.company} onChange={set('company')} />
          <label className="lbl">Contact email <small className="muted">(optional)</small></label>
          <input type="email" value={form.contact_email} onChange={set('contact_email')} />
          <label className="lbl">Reason for connecting back to your school <small className="muted">(optional)</small></label>
          <textarea rows={3} maxLength={1000} value={form.connect_reason} onChange={set('connect_reason')} />
        </div>
        <p><button className="btn primary" disabled={busy || !schoolId}>{busy ? 'Submitting…' : 'Register'}</button></p>
      </form>
      {!googleCredential && (
        <>
          <div className="divider">or</div>
          <GoogleSignIn onCredential={google} onError={setError} />
        </>
      )}
      <p className="small">Already registered? <Link to="/login">Login</Link></p>
    </div>
  );
}
