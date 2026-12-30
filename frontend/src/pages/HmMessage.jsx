import { Link, useParams } from 'react-router-dom';
import { api } from '../api.js';
import { Img, Loading, useLoad } from '../components/ui.jsx';

export default function HmMessage() {
  const { id } = useParams();
  const { data, error, loading } = useLoad(() => api(`/schools/${id}/hm-message`), [id]);

  return (
    <Loading loading={loading} error={error}>
      {data && (
        <div className="hm-page">
          <p><Link to={`/schools/${id}`}>← Back to {data.school_name}</Link></p>
          <div className="card">
            <h1>HM Message</h1>
            <p className="muted">{data.school_name}</p>
            <Img src={data.headmaster_photo_url} alt={data.headmaster_name || 'Headmaster'} className="hm-photo" />
            <p className="justify pre">{data.message || 'The headmaster has not added a message yet.'}</p>
            {data.headmaster_name && <p className="hm-sign">— {data.headmaster_name}, Headmaster</p>}
          </div>
        </div>
      )}
    </Loading>
  );
}
