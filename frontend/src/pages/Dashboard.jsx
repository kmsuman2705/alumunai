import { Link } from 'react-router-dom';
import { api, fmtDate } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Empty, Loading, useLoad } from '../components/ui.jsx';

const Stat = ({ label, value }) => (
  <div className="card stat"><b>{value ?? 0}</b><span>{label}</span></div>
);

export function AdminStats() {
  const { data, error, loading } = useLoad(() => api('/admin/stats'));
  return (
    <Loading loading={loading} error={error}>
      {data && (
        <>
          <div className="cards">
            <Stat label="Pending approvals" value={data.pending_approvals} />
            <Stat label="Total users" value={data.total_users} />
            <Stat label="Active users" value={data.active_users} />
            <Stat label="Inactive users" value={data.inactive_users} />
            <Stat label="Schools" value={data.schools} />
            <Stat label="Alumni profiles" value={data.alumni_profiles} />
          </div>
          <div className="grid2">
            <div className="card"><h3>Users by role</h3>
              <table><tbody>{Object.entries(data.users_by_role).map(([k, v]) => <tr key={k}><td>{k}</td><td>{v}</td></tr>)}</tbody></table></div>
            <div className="card"><h3>Registration status</h3>
              <table><tbody>{Object.entries(data.users_by_status).map(([k, v]) => <tr key={k}><td>{k.replaceAll('_', ' ')}</td><td>{v}</td></tr>)}</tbody></table></div>
          </div>
          <div className="card"><h3>Recent activity</h3>
            <table><tbody>{data.recent_activity.map((u) => (
              <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.role}</td><td>{u.status.replaceAll('_', ' ')}</td></tr>))}</tbody></table></div>
        </>
      )}
    </Loading>
  );
}

function MeoStats() {
  const { data, error, loading } = useLoad(() => api('/stats/district'));
  return (
    <Loading loading={loading} error={error}>
      {data && (
        <>
          <h2>District overview — {data.district}{data.mandal && ` / ${data.mandal}`}</h2>
          <div className="cards">
            <Stat label="Schools" value={data.schools} />
            <Stat label="Total students" value={data.total_students} />
            <Stat label="Approved students" value={data.approved_students} />
            <Stat label="Awaiting my approval" value={data.pending_approvals} />
            <Stat label="Alumni" value={data.alumni} />
          </div>
        </>
      )}
    </Loading>
  );
}

function HeadmasterStats() {
  const { data, error, loading } = useLoad(() => api('/stats/school'));
  return (
    <Loading loading={loading} error={error}>
      {data && (
        <div className="cards">
          <Stat label="Pending student approvals" value={data.pending_approvals} />
          <Stat label="Staff" value={data.staff} />
          <Stat label="Facilities" value={data.facilities} />
          <Stat label="News articles" value={data.news} />
          <Stat label="Events" value={data.events} />
        </div>
      )}
    </Loading>
  );
}

function MemberHome() {
  const { data, error, loading } = useLoad(() => api('/events/mine'));
  return (
    <div className="card">
      <h2>My event registrations</h2>
      <Loading loading={loading} error={error}>
        {data && data.length === 0 && <Empty>You have not registered for any events. <Link to="/events">Browse events</Link></Empty>}
        {(data || []).map((e) => <p key={e.id}><b>{e.title}</b> — {fmtDate(e.event_date)} · {e.venue}</p>)}
      </Loading>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  return (
    <>
      <h1>Welcome, {user.first_name}</h1>
      <p className="muted">{user.role}{user.school_name && ` · ${user.school_name}`}</p>
      {user.role === 'ADMIN' && <AdminStats />}
      {user.role === 'MEO' && <MeoStats />}
      {user.role === 'HEADMASTER' && <HeadmasterStats />}
      {(user.role === 'STUDENT' || user.role === 'ALUMNI') && <MemberHome />}
      <div className="row">
        {user.school_id && <Link className="btn" to={`/schools/${user.school_id}`}>My school</Link>}
        <Link className="btn" to="/alumni">Alumni directory</Link>
        <Link className="btn" to="/events">Events</Link>
        {['HEADMASTER', 'MEO', 'ADMIN'].includes(user.role) && <Link className="btn primary" to="/approvals">Registration approvals</Link>}
        {['MEO', 'ADMIN'].includes(user.role) && <Link className="btn" to="/headmasters">Head Masters</Link>}
      </div>
    </>
  );
}
