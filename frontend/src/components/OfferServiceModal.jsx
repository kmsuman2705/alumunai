import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { useAuth } from '../auth.jsx';
import { Alert } from './ui.jsx';

const OFFERING_TYPES = [
  'Mentoring',
  'Guest Lecture',
  'Event Sponsorship',
  'Career Guidance',
  'Skill Workshop',
  'Other',
];

export default function OfferServiceModal({ schoolId, schoolName, needId = null, needTitle = null, onClose, onSuccess }) {
  const { user } = useAuth();
  const [form, setForm] = useState({
    offering_type: 'Mentoring',
    title: needTitle ? `Support for: ${needTitle}` : '',
    description: '',
    session_type: 'Online',
    target_audience: 'Class 9 & 10 Students',
    availability: '',
    mentoring_plan: '',
    duration_hours: '1 hour session',
    agreed_safety: false,
    agreed_content: false,
    agreed_conduct: false,
    disclaimer_signature_name: user ? `${user.first_name || ''} ${user.last_name || ''}`.trim() : '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const set = (k) => (e) =>
    setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value });

  const allAgreed = form.agreed_safety && form.agreed_content && form.agreed_conduct;

  const submit = async (e) => {
    e.preventDefault();
    setError('');

    if (!allAgreed) {
      setError('Please check all three safety and content review confirmation boxes.');
      return;
    }

    if (!form.disclaimer_signature_name.trim()) {
      setError('Please type your full legal name as digital signature.');
      return;
    }

    setLoading(true);
    try {
      const body = {
        school_id: schoolId,
        need_id: needId || null,
        offering_type: form.offering_type,
        title: form.title.trim(),
        description: form.description.trim(),
        session_type: form.session_type,
        target_audience: form.target_audience.trim() || null,
        availability: form.availability.trim(),
        mentoring_plan: form.mentoring_plan.trim() || null,
        duration_hours: form.duration_hours.trim() || null,
        disclaimer_signed: true,
        disclaimer_signature_name: form.disclaimer_signature_name.trim(),
      };
      await api('/offerings', { method: 'POST', body });
      if (onSuccess) onSuccess();
      if (onClose) onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Offer service or mentoring" onClick={onClose}>
      <div className="modal" style={{ maxWidth: 750, maxHeight: '90vh', overflowY: 'auto' }} onClick={(e) => e.stopPropagation()}>
        <div className="row between">
          <h2>Offer Mentoring, Guest Lecture or Support</h2>
          <button type="button" className="btn small" onClick={onClose}>✕</button>
        </div>
        <p className="muted small" style={{ margin: '4px 0 16px 0' }}>
          Offering support to: <b>{schoolName}</b>
          {needTitle && <> · Against need: <i>{needTitle}</i></>}
        </p>

        <form onSubmit={submit} className="form grid2">
          <div>
            <label className="lbl">Type of offering *</label>
            <select value={form.offering_type} onChange={set('offering_type')}>
              {OFFERING_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

          <div>
            <label className="lbl">Session format *</label>
            <select value={form.session_type} onChange={set('session_type')}>
              <option value="Online">Online Video / Virtual</option>
              <option value="In-Person">In-Person at School Campus</option>
              <option value="Hybrid">Hybrid (Online + In-Person)</option>
            </select>
          </div>

          <div className="span2">
            <label className="lbl">Title of your session or program *</label>
            <input
              required
              placeholder="e.g. Career in Software & Web Technology / Science Fair Mentorship"
              value={form.title}
              onChange={set('title')}
            />
          </div>

          <div className="span2">
            <label className="lbl">Description & session topics *</label>
            <textarea
              required
              rows={3}
              placeholder="Outline what topics you will cover, key learning outcomes, or what support you are offering."
              value={form.description}
              onChange={set('description')}
            />
          </div>

          <div>
            <label className="lbl">Target student group / class</label>
            <input
              placeholder="e.g. Class 9 & 10 / High School Girls / All Students"
              value={form.target_audience}
              onChange={set('target_audience')}
            />
          </div>

          <div>
            <label className="lbl">Estimated duration / schedule</label>
            <input
              placeholder="e.g. 1 hour session / 4 weekly sessions"
              value={form.duration_hours}
              onChange={set('duration_hours')}
            />
          </div>

          <div className="span2">
            <label className="lbl">Your availability *</label>
            <input
              required
              placeholder="e.g. Weekends (Saturdays 3 PM - 4 PM) / Second Saturday of next month"
              value={form.availability}
              onChange={set('availability')}
            />
          </div>

          <div className="span2">
            <label className="lbl">How do you want to offer mentoring / plan for students?</label>
            <textarea
              rows={3}
              placeholder="e.g. Interactive presentation with Q&A; group mentoring in computer lab; guiding students on project ideas with designated teacher coordinator."
              value={form.mentoring_plan}
              onChange={set('mentoring_plan')}
            />
          </div>

          {/* Safety & Security Disclaimer and Signature Box */}
          <div className="span2 panel" style={{ background: 'var(--bg-alt, #f8fafc)', border: '1px solid var(--border, #cbd5e1)', padding: 16 }}>
            <div className="row between">
              <h4 style={{ margin: 0, color: 'var(--primary, #0f766e)' }}>
                🛡️ Mentor Safety, Security & Content Review Agreement
              </h4>
              <Link to="/mentor-guidelines" target="_blank" className="small" style={{ textDecoration: 'underline' }}>
                Read full guidelines ↗
              </Link>
            </div>
            <p className="small muted" style={{ margin: '8px 0 12px 0' }}>
              To protect school students and maintain high academic standards, all mentors must agree to these terms.
              Offerings are reviewed and approved by the Head Master before being delivered to students.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, margin: '12px 0' }}>
              <label className="check small" style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                <input
                  type="checkbox"
                  required
                  checked={form.agreed_safety}
                  onChange={set('agreed_safety')}
                  style={{ marginTop: 3 }}
                />
                <span>
                  <b>Child Safety & POCSO Compliance:</b> I will not engage in unmonitored private 1-on-1 communications
                  with minor students. All sessions will be conducted with a designated school teacher or Head Master present.
                </span>
              </label>

              <label className="check small" style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                <input
                  type="checkbox"
                  required
                  checked={form.agreed_content}
                  onChange={set('agreed_content')}
                  style={{ marginTop: 3 }}
                />
                <span>
                  <b>Head Master Content Review:</b> All presentation slides, lecture materials, and syllabus outlines
                  will be submitted to and approved by the Head Master prior to the session.
                </span>
              </label>

              <label className="check small" style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                <input
                  type="checkbox"
                  required
                  checked={form.agreed_conduct}
                  onChange={set('agreed_conduct')}
                  style={{ marginTop: 3 }}
                />
                <span>
                  <b>Ethical Conduct & Data Privacy:</b> I will not promote commercial services or products, nor collect or
                  share student personal information.
                </span>
              </label>
            </div>

            <div style={{ marginTop: 14 }}>
              <label className="lbl">
                Digital Signature (Type your Full Legal Name to sign) *
              </label>
              <input
                required
                placeholder="e.g. K. Satyanarayana Rao"
                value={form.disclaimer_signature_name}
                onChange={set('disclaimer_signature_name')}
              />
              <span className="small muted">
                By typing your name, you legally confirm your agreement to these safety, security, and review obligations.
              </span>
            </div>
          </div>

          <div className="span2">
            <Alert>{error}</Alert>
            <div className="row" style={{ gap: 12, marginTop: 8 }}>
              <button className="btn primary" disabled={loading || !allAgreed}>
                {loading ? 'Submitting…' : 'Digitally Sign & Submit Offering'}
              </button>
              <button type="button" className="btn" onClick={onClose} disabled={loading}>
                Cancel
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
