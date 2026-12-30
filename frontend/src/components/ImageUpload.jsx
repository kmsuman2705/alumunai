import { useRef, useState } from 'react';
import { uploadImage } from '../api.js';
import { Alert } from './ui.jsx';

/** Single image (multiple=false, value is a URL) or gallery (multiple=true, value is an array). */
export default function ImageUpload({ category, value, onChange, multiple = false, label }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const input = useRef(null);
  const urls = multiple ? value || [] : value ? [value] : [];

  const pick = async (e) => {
    const files = Array.from(e.target.files || []);
    e.target.value = '';
    if (!files.length) return;
    setBusy(true);
    setError('');
    try {
      const added = [];
      for (const f of multiple ? files : files.slice(0, 1)) added.push(await uploadImage(f, category));
      onChange(multiple ? [...urls, ...added] : added[0]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const remove = (u) => onChange(multiple ? urls.filter((x) => x !== u) : null);

  return (
    <div className="image-upload">
      {label && <label className="lbl">{label}</label>}
      <div className="thumbs">
        {urls.map((u) => (
          <div className="thumb" key={u}>
            <img src={u} alt="" />
            <button type="button" className="x" onClick={() => remove(u)} aria-label="Remove image">×</button>
          </div>
        ))}
        {(multiple || urls.length === 0) && (
          <button type="button" className="btn small" disabled={busy} onClick={() => input.current.click()}>
            {busy ? 'Uploading…' : multiple ? '+ Add images' : '+ Upload image'}
          </button>
        )}
      </div>
      <input ref={input} type="file" hidden multiple={multiple} accept="image/jpeg,image/png,image/gif,image/webp" onChange={pick} />
      <Alert>{error}</Alert>
    </div>
  );
}
