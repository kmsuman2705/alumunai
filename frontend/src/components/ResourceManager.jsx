import { useState } from 'react';
import { api } from '../api.js';
import ImageUpload from './ImageUpload.jsx';
import LocationSelect from './LocationSelect.jsx';
import { Alert, Empty, Loading, useLoad } from './ui.jsx';

const toInput = (f, v) => {
  if (f.type === 'checkbox') return !!v;
  if (f.type === 'images') return v || [];
  if (f.type === 'datetime') return v ? String(v).slice(0, 16) : '';
  return v ?? '';
};

const toPayload = (f, v) => {
  if (f.type === 'checkbox' || f.type === 'images') return v;
  if (f.type === 'number') return v === '' || v === null ? null : Number(v);
  if (f.type === 'image' || f.type === 'datetime') return v || null;
  return typeof v === 'string' && v.trim() === '' ? null : v;
};

export function FormFields({ fields, form, setForm }) {
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  return fields.map((f) => {
    if (f.type === 'location') {
      return (
        <div key="location" className="span2">
          <LocationSelect required districtId={form.district_id} mandalId={form.mandal_id}
            onChange={(l) => setForm((x) => ({ ...x, ...l }))} />
        </div>
      );
    }
    if (f.type === 'image' || f.type === 'images') {
      return (
        <div key={f.name} className="span2">
          <ImageUpload label={f.label} category={f.category} multiple={f.type === 'images'}
            value={form[f.name]} onChange={(v) => set(f.name, v)} />
        </div>
      );
    }
    if (f.type === 'checkbox') {
      return (
        <label key={f.name} className="check">
          <input type="checkbox" checked={!!form[f.name]} onChange={(e) => set(f.name, e.target.checked)} /> {f.label}
        </label>
      );
    }
    const common = { value: form[f.name] ?? '', required: f.required, onChange: (e) => set(f.name, e.target.value) };
    return (
      <div key={f.name} className={f.type === 'textarea' ? 'span2' : ''}>
        <label className="lbl">{f.label}{f.required && ' *'}</label>
        {f.type === 'textarea' ? (
          <textarea rows={f.rows || 4} {...common} />
        ) : f.type === 'select' ? (
          <select {...common}>
            {!f.required && <option value="">—</option>}
            {f.options.map((o) => {
              const v = typeof o === 'string' ? o : o.value;
              return <option key={v} value={v}>{typeof o === 'string' ? o : o.label}</option>;
            })}
          </select>
        ) : (
          <input type={f.type === 'datetime' ? 'datetime-local' : f.type || 'text'} placeholder={f.placeholder}
            min={f.min} max={f.max} {...common} />
        )}
      </div>
    );
  });
}

/**
 * Generic list + create/edit/delete screen used by staff, facilities, news, events, donors, schools…
 * endpoint: REST collection. params: query for GET. createExtra: extra body fields (e.g. school_id).
 */
export default function ResourceManager({
  title, endpoint, params, createExtra = {}, fields, columns, defaults = {}, extraActions,
  canCreate = true, canDelete = true, singular = 'item', mapItem,
}) {
  const { data, error, loading, reload } = useLoad(() => api(endpoint, { params }), [endpoint, JSON.stringify(params)]);
  const [editing, setEditing] = useState(null); // null | {id?: number}
  const [form, setForm] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  const start = (item) => {
    const base = {};
    fields.forEach((f) => {
      if (f.type === 'location') {
        base.district_id = item ? item.district_id : null;
        base.mandal_id = item ? item.mandal_id : null;
      } else {
        base[f.name] = toInput(f, item ? item[f.name] : defaults[f.name]);
      }
    });
    setForm(base);
    setEditing(item ? { id: item.id } : {});
    setFormError('');
  };

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setFormError('');
    try {
      const body = { ...createExtra };
      fields.forEach((f) => {
        if (f.type === 'location') {
          body.district_id = form.district_id;
          body.mandal_id = form.mandal_id;
        } else if (!f.createOnly || !editing.id) {
          body[f.name] = toPayload(f, form[f.name]);
        }
      });
      await api(editing.id ? `${endpoint}/${editing.id}` : endpoint, { method: editing.id ? 'PUT' : 'POST', body });
      setEditing(null);
      reload();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const remove = async (item) => {
    if (!window.confirm(`Delete this ${singular}?`)) return;
    try {
      await api(`${endpoint}/${item.id}`, { method: 'DELETE' });
      reload();
    } catch (err) {
      alert(err.message);
    }
  };

  const items = data ? (mapItem ? data.map(mapItem) : data) : [];

  return (
    <div className="card">
      <div className="row between">
        <h2>{title}</h2>
        {canCreate && !editing && <button className="btn primary" onClick={() => start(null)}>+ Add {singular}</button>}
      </div>

      {editing && (
        <form className="form grid2 panel" onSubmit={save}>
          <h3 className="span2">{editing.id ? `Edit ${singular}` : `New ${singular}`}</h3>
          <FormFields fields={fields} form={form} setForm={setForm} />
          <div className="span2">
            <Alert>{formError}</Alert>
            <button className="btn primary" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>{' '}
            <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}

      <Loading loading={loading} error={error}>
        {items.length === 0 ? <Empty /> : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>{columns.map((c) => <th key={c.label}>{c.label}</th>)}<th /></tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.id}>
                    {columns.map((c) => <td key={c.label}>{c.render ? c.render(it) : it[c.key] ?? ''}</td>)}
                    <td className="actions">
                      {extraActions && extraActions(it, reload)}
                      <button className="btn small" onClick={() => start(it)}>Edit</button>
                      {canDelete && <button className="btn small danger" onClick={() => remove(it)}>Delete</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Loading>
    </div>
  );
}
