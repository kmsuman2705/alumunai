import { GoogleLogin, GoogleOAuthProvider } from '@react-oauth/google';
import { useEffect, useState } from 'react';
import { api } from '../api.js';

/** Google Identity Services button. onCredential receives the Google ID token (verified by the API). */
export default function GoogleSignIn({ onCredential, onError }) {
  const [clientId, setClientId] = useState(undefined);

  useEffect(() => {
    api('/auth/config').then((c) => setClientId(c.google_client_id || null)).catch(() => setClientId(null));
  }, []);

  if (clientId === undefined) return null;
  if (!clientId) {
    return <p className="muted small">Google sign-in is not configured (set GOOGLE_CLIENT_ID on the server).</p>;
  }
  return (
    <GoogleOAuthProvider clientId={clientId}>
      <div className="google-btn">
        <GoogleLogin
          onSuccess={(r) => onCredential(r.credential)}
          onError={() => onError && onError('Google sign-in failed')}
          text="continue_with"
        />
      </div>
    </GoogleOAuthProvider>
  );
}
