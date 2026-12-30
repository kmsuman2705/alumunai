import { useEffect, useState } from 'react';
import { api } from '../api.js';
import LocationSelect from './LocationSelect.jsx';

/** District → Mandal → School cascading dropdowns. onChange receives the school id (or null). */
export default function SchoolPicker({ schoolId, onChange, required = false, allowAll = false }) {
  const [loc, setLoc] = useState({ district_id: null, mandal_id: null });
  const [schools, setSchools] = useState([]);

  useEffect(() => {
    if (!loc.mandal_id && !loc.district_id) {
      setSchools([]);
      return;
    }
    api('/schools', { params: { district_id: loc.district_id, mandal_id: loc.mandal_id } })
      .then(setSchools)
      .catch(() => setSchools([]));
  }, [loc.district_id, loc.mandal_id]);

  return (
    <>
      <LocationSelect districtId={loc.district_id} mandalId={loc.mandal_id} allowAll={allowAll}
        onChange={(l, opts) => { setLoc(l); if (!opts?.auto) onChange(null); }} />
      <label className="lbl">School{required && ' *'}</label>
      <select value={schoolId || ''} required={required} disabled={!loc.district_id}
        onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
        <option value="">{loc.district_id ? (schools.length ? 'Select school' : 'No schools found') : 'Select district first'}</option>
        {schools.map((s) => <option key={s.id} value={s.id}>{s.name} — {s.mandal_name}</option>)}
      </select>
    </>
  );
}
