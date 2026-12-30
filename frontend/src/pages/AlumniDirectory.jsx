import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import SchoolPicker from '../components/SchoolPicker.jsx';
import { Avatar, Empty, Loading, useLoad } from '../components/ui.jsx';

export default function AlumniDirectory() {
  const [schoolId, setSchoolId] = useState(null);
  const [year, setYear] = useState('');
  const [q, setQ] = useState('');
  const [applied, setApplied] = useState({});
  const { data, error, loading } = useLoad(() => api('/alumni', { params: applied }), [JSON.stringify(applied)]);

  const search = (e) => {
    e.preventDefault();
    setApplied({ school_id: schoolId, batch_year: year, q });
  };

  return (
    <>
      <h1>Alumni Directory</h1>
      <form className="card" onSubmit={search}>
        <SchoolPicker schoolId={schoolId} onChange={setSchoolId} allowAll />
        <div className="grid2">
          <div><label className="lbl">Batch year</label><input type="number" value={year} onChange={(e) => setYear(e.target.value)} /></div>
          <div><label className="lbl">Name / occupation / company</label><input value={q} onChange={(e) => setQ(e.target.value)} /></div>
        </div>
        <p><button className="btn primary">Search</button></p>
      </form>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 && <Empty>No alumni profiles found.</Empty>}
        <div className="cards">
          {(data || []).map((a) => (
            <div className="item-card" key={a.id}>
              <div className="row"><Avatar src={a.photo_url} name={a.name} />
                <div><h3><Link to={`/alumni/${a.id}`}>{a.name}</Link></h3>
                  <span className="muted small">{a.school_name} · Batch {a.batch_year || '—'}</span></div></div>
              <p className="small">{a.occupation}{a.company && ` · ${a.company}`}{a.location && ` · ${a.location}`}</p>
            </div>
          ))}
        </div>
      </Loading>
    </>
  );
}
