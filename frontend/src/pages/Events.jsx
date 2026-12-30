import { useState } from 'react';
import { useAuth } from '../auth.jsx';
import EventList from '../components/EventList.jsx';
import SchoolPicker from '../components/SchoolPicker.jsx';

export default function Events() {
  const { user } = useAuth();
  const [schoolId, setSchoolId] = useState(user.school_id);
  return (
    <>
      <h1>Events</h1>
      {!user.school_id && (
        <div className="card"><SchoolPicker schoolId={schoolId} onChange={setSchoolId} /></div>
      )}
      {schoolId ? <EventList schoolId={schoolId} /> : <p className="muted">Select a school to see its events.</p>}
    </>
  );
}
