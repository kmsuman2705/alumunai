import { Link } from 'react-router-dom';

export default function MentorDisclaimer() {
  return (
    <div className="card" style={{ maxWidth: 900, margin: '0 auto' }}>
      <h1>Mentor Safety, Security & Content Review Policy</h1>
      <p className="muted" style={{ fontSize: '1.05rem', lineHeight: 1.6 }}>
        Guidelines and code of conduct for alumni and volunteer mentors offering Mentoring, Guest Lectures,
        Career Guidance, and Event Sponsorships to students in Andhra Pradesh District Schools.
      </p>

      <hr style={{ margin: '20px 0', borderColor: 'var(--border, #e2e8f0)' }} />

      <section style={{ marginBottom: 24 }}>
        <h3>1. Child Safety & POCSO Compliance</h3>
        <p>
          The safety, dignity, and psychological well-being of school students is our highest priority.
          All mentors must strictly adhere to Indian child protection laws (including the Protection of Children from Sexual Offences - POCSO Act) and Andhra Pradesh Education Department safety guidelines:
        </p>
        <ul style={{ paddingLeft: 24, lineHeight: 1.8 }}>
          <li>
            <b>No Unmonitored 1-on-1 Contact:</b> Mentors must never engage in private, unmonitored 1-on-1 communications
            (such as private messaging, unauthorized video calls, or secret social media exchanges) with minor students.
          </li>
          <li>
            <b>Teacher / School Oversight:</b> All mentoring sessions, whether conducted online, hybrid, or in-person on campus,
            must take place with a designated school teacher, coordinator, or the Head Master present.
          </li>
          <li>
            <b>Safe Campus Etiquette:</b> In-person visits and guest lectures must be scheduled during official school hours with
            advance written approval from the Head Master.
          </li>
        </ul>
      </section>

      <section style={{ marginBottom: 24 }}>
        <h3>2. Session Content & Curriculum Review</h3>
        <p>
          To ensure that all guidance delivered to students is age-appropriate, pedagogically sound, and aligned with school values:
        </p>
        <ul style={{ paddingLeft: 24, lineHeight: 1.8 }}>
          <li>
            <b>Prior Approval Required:</b> All presentation slides, lecture outlines, reading materials, and session topics
            must be submitted to and reviewed by the Head Master before being delivered to students.
          </li>
          <li>
            <b>No Commercial or Promotional Material:</b> Mentors may not promote commercial products, private coaching centers,
            paid services, religious/political ideologies, or solicit personal/financial information from students or their families.
          </li>
          <li>
            <b>Academic & Career Focus:</b> Content must focus constructively on academic enrichment, skill development,
            career exploration, competitive exam awareness, mental wellness, and positive motivation.
          </li>
        </ul>
      </section>

      <section style={{ marginBottom: 24 }}>
        <h3>3. Student Data Privacy & Ethical Conduct</h3>
        <ul style={{ paddingLeft: 24, lineHeight: 1.8 }}>
          <li>
            <b>Confidentiality:</b> Mentors must never publish, record, photograph, or distribute students' personal data,
            photographs, or academic records on personal social media or external websites without formal departmental authorization.
          </li>
          <li>
            <b>Inclusivity and Respect:</b> Mentors must treat every student with equal respect, encouraging curiosity regardless of
            gender, caste, religion, socio-economic background, or academic performance.
          </li>
          <li>
            <b>Reporting Obligations:</b> If any student shares a safety concern, distress, or personal grievance during a session,
            the mentor must promptly inform the Head Master or school counseling authority.
          </li>
        </ul>
      </section>

      <section style={{ marginBottom: 24 }}>
        <h3>4. Digital Acknowledgement & Signing</h3>
        <p>
          Before any service offering (Mentoring, Guest Lecture, or Sponsorship) can be submitted for school consideration,
          the alumnus must digitally sign this safety and security disclaimer. The digital signature records the alumnus's
          typed full name, verified user identity, and timestamp on the permanent audit log.
        </p>
      </section>

      <div className="panel" style={{ background: 'var(--bg-alt, #f8fafc)', padding: 16, marginTop: 24, borderRadius: 8 }}>
        <h4>Ready to contribute back to your school?</h4>
        <p className="small muted">
          You can offer mentoring, guest lectures, or event sponsorships on any school's detail page or from your alumni profile.
        </p>
        <div className="row" style={{ marginTop: 12, gap: 12 }}>
          <Link to="/schools" className="btn primary small">Browse Schools</Link>
          <Link to="/my-alumni-profile" className="btn small">My Alumni Profile</Link>
        </div>
      </div>
    </div>
  );
}
