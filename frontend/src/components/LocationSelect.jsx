import { useEffect, useRef, useState } from 'react';
import { api } from '../api.js';

const DEFAULT_DISTRICT = 'Konaseema'; // Dr. B. R. Ambedkar Konaseema

/**
 * State is fixed to Andhra Pradesh; districts and mandals come from the API.
 * When no district is chosen yet, Dr. B. R. Ambedkar Konaseema is selected and only its mandals are loaded.
 * onChange(location, { auto: true }) is used for that automatic selection.
 */
export default function LocationSelect({ districtId, mandalId, onChange, required = false, allowAll = false }) {
  const [districts, setDistricts] = useState([]);
  const [mandals, setMandals] = useState([]);
  const defaulted = useRef(false);

  useEffect(() => {
    api('/locations/districts').then(setDistricts).catch(() => setDistricts([]));
  }, []);

  useEffect(() => {
    if (defaulted.current || districts.length === 0) return;
    defaulted.current = true;
    const d = districts.find((x) => x.name.includes(DEFAULT_DISTRICT));
    if (d && !districtId) onChange({ district_id: d.id, mandal_id: null }, { auto: true });
  }, [districts]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!districtId) {
      setMandals([]);
      return;
    }
    api('/locations/mandals', { params: { district_id: districtId } }).then(setMandals).catch(() => setMandals([]));
  }, [districtId]);

  const num = (v) => (v ? Number(v) : null);

  return (
    <div className="grid3">
      <div>
        <label className="lbl">State</label>
        <select disabled value="ap">
          <option value="ap">Andhra Pradesh</option>
        </select>
      </div>
      <div>
        <label className="lbl">District{required && ' *'}</label>
        <select value={districtId || ''} required={required}
          onChange={(e) => onChange({ district_id: num(e.target.value), mandal_id: null })}>
          <option value="">{allowAll ? 'All districts' : 'Select district'}</option>
          {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </select>
      </div>
      <div>
        <label className="lbl">Mandal{required && ' *'}</label>
        <select value={mandalId || ''} required={required} disabled={!districtId}
          onChange={(e) => onChange({ district_id: districtId, mandal_id: num(e.target.value) })}>
          <option value="">{allowAll ? 'All mandals' : 'Select mandal'}</option>
          {mandals.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
        </select>
      </div>
    </div>
  );
}
