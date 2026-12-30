import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './auth.jsx';
import Layout from './components/Layout.jsx';
import Admin from './pages/Admin.jsx';
import AlumniDetail from './pages/AlumniDetail.jsx';
import AlumniDirectory from './pages/AlumniDirectory.jsx';
import Approvals from './pages/Approvals.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Events from './pages/Events.jsx';
import { ForgotPassword, ResetPassword } from './pages/ForgotPassword.jsx';
import Headmasters from './pages/Headmasters.jsx';
import HmMessage from './pages/HmMessage.jsx';
import Home from './pages/Home.jsx';
import Login from './pages/Login.jsx';
import Manage from './pages/Manage.jsx';
import MentorDisclaimer from './pages/MentorDisclaimer.jsx';
import MyAlumniProfile from './pages/MyAlumniProfile.jsx';
import Profile from './pages/Profile.jsx';
import Register from './pages/Register.jsx';
import Requests from './pages/Requests.jsx';
import SchoolDetail from './pages/SchoolDetail.jsx';
import Schools from './pages/Schools.jsx';

function Protected({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/dashboard" replace />;
  return children;
}

export default function App() {
  const P = (el, roles) => <Protected roles={roles}>{el}</Protected>;
  const MEMBER = ['STUDENT', 'ALUMNI'];
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/schools" element={<Schools />} />
        <Route path="/schools/:id" element={P(<SchoolDetail />)} />
        <Route path="/schools/:id/hm-message" element={P(<HmMessage />)} />
        <Route path="/dashboard" element={P(<Dashboard />)} />
        <Route path="/profile" element={P(<Profile />)} />
        <Route path="/alumni" element={P(<AlumniDirectory />)} />
        <Route path="/alumni/:id" element={P(<AlumniDetail />)} />
        <Route path="/my-alumni-profile" element={P(<MyAlumniProfile />, MEMBER)} />
        <Route path="/requests" element={P(<Requests />)} />
        <Route path="/events" element={P(<Events />)} />
        <Route path="/mentor-guidelines" element={<MentorDisclaimer />} />
        <Route path="/manage" element={P(<Manage />, ['HEADMASTER', 'ADMIN'])} />
        <Route path="/approvals" element={P(<Approvals />, ['HEADMASTER', 'MEO', 'ADMIN'])} />
        <Route path="/headmasters" element={P(<Headmasters />, ['MEO', 'ADMIN'])} />
        <Route path="/admin" element={P(<Admin />, ['ADMIN'])} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
