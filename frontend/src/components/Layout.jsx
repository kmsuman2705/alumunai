import { Link, NavLink, useNavigate } from 'react-router-dom';
import { ROLE_LABEL, useAuth } from '../auth.jsx';

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const role = user?.role;
  const member = role === 'STUDENT' || role === 'ALUMNI';

  const links = user
    ? [
        ['/dashboard', 'Dashboard'],
        ['/schools', 'Schools'],
        ['/alumni', 'Alumni'],
        ['/events', 'Events'],
        member && ['/my-alumni-profile', 'My Alumni Profile'],
        ['/mentor-guidelines', 'Mentor Guidelines'],
        ['/requests', 'Contact Requests'],
        (role === 'HEADMASTER' || role === 'ADMIN') && ['/manage', 'Manage School'],
        (role === 'HEADMASTER' || role === 'MEO' || role === 'ADMIN') && ['/approvals', 'Approvals'],
        (role === 'MEO' || role === 'ADMIN') && ['/headmasters', 'Head Masters'],
        role === 'ADMIN' && ['/admin', 'Admin'],
      ].filter(Boolean)
    : [['/schools', 'Browse Schools']];

  const doLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <>
      <div className="topbar-stripe" aria-hidden="true" />
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden="true">🎓</span>
          <span className="brand-text">Student Alumni Portal<small>Andhra Pradesh · District Education</small></span>
        </Link>
        <nav>
          {links.map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}
        </nav>
        <div className="userbox">
          {user ? (
            <>
              <Link to="/profile" className="who">{user.first_name} <small>({ROLE_LABEL[role]})</small></Link>
              <button className="btn small" onClick={doLogout}>Logout</button>
            </>
          ) : (
            <>
              <Link className="btn small" to="/login">Login</Link>
              <Link className="btn small primary" to="/register">Register</Link>
            </>
          )}
        </div>
      </header>
      <main className="container">{children}</main>
      <footer className="footer">Student Alumni Portal — Andhra Pradesh · support@schoolalumni.edu.in</footer>
    </>
  );
}
