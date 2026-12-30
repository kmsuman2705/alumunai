import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import LocationSelect from '../components/LocationSelect.jsx';
import { Empty, Loading, useLoad } from '../components/ui.jsx';

export default function Schools() {
  const [loc, setLoc] = useState({ district_id: null, mandal_id: null });
  const [q, setQ] = useState('');
  const [applied, setApplied] = useState({});
  const { data, error, loading } = useLoad(() => api('/schools', { params: applied }), [JSON.stringify(applied)]);

  const search = (e) => {
    e.preventDefault();
    setApplied({ ...loc, q });
  };

  return (
    <>
      <h1>Browse Schools</h1>
      <form className="card" onSubmit={search}>
        <LocationSelect districtId={loc.district_id} mandalId={loc.mandal_id} allowAll
          onChange={(l, opts) => { setLoc(l); if (opts?.auto) setApplied((a) => ({ ...a, ...l })); }} />
        <label className="lbl">Name, code or village</label>
        <input value={q} onChange={(e) => setQ(e.target.value)} />
        <p><button className="btn primary">Search</button></p>
      </form>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 && <Empty>No schools found.</Empty>}
        <div className="cards">
          {(data || []).map((s) => (
            <div className="item-card" key={s.id}>
              <div className="school-head">
                {s.logo_url && <img className="logo" src={s.logo_url} alt="" />}
                <div>
                  <h3><Link to={`/schools/${s.id}`}>{s.name}</Link></h3>
                  <span className="muted small">{s.village ? `${s.village}, ` : ''}{s.mandal_name}, {s.district_name}</span>
                </div>
              </div>
              <span className="small muted">Code: {s.code}</span>
            </div>
          ))}
        </div>
      </Loading>
    </>
  );
}
