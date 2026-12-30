import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../api.js';
import { useAuth } from '../auth.jsx';
import GoogleSignIn from '../components/GoogleSignIn.jsx';
import { Alert } from '../components/ui.jsx';

export default function Login() {
  const { login, setUser } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(email, password);
      navigate('/dashboard');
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
      if (err instanceof ApiError && err.status === 409 && err.detail === 'REGISTRATION_REQUIRED') {
        navigate('/register', { state: { credential } });
      } else {
        setError(err.message);
      }
    }
  };

  return (
    <div className="card auth-box">
      <h1>Login</h1>
      <Alert>{error}</Alert>
      <form className="form" onSubmit={submit}>
        <label className="lbl">Email</label>
        <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
        <label className="lbl">Password</label>
        <input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        <p><button className="btn primary" disabled={busy}>{busy ? 'Signing in…' : 'Login'}</button></p>
      </form>
      <div className="divider">or</div>
      <GoogleSignIn onCredential={google} onError={setError} />
      <p className="small"><Link to="/forgot-password">Forgot password?</Link> · <Link to="/register">Create an account</Link></p>
    </div>
  );
}
