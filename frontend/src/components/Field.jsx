import { useEffect, useState } from 'react';

/**
 * field: { name, label, type, options, required, wide, rows, accept, lang, placeholder }
 * type: text | email | tel | url | number | date | time | textarea | select | image | boolean
 */
export default function Field({ field, value, current, error, onChange }) {
  const { name, label, type = 'text', options, required, wide, rows = 4, lang } = field;
  const id = `f-${name}`;
  const [preview, setPreview] = useState('');

  useEffect(() => {
    if (!(value instanceof File)) { setPreview(''); return undefined; }
    const url = URL.createObjectURL(value);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [value]);

  const common = { id, name, lang, required, 'aria-invalid': Boolean(error), 'aria-describedby': error ? `${id}-error` : undefined };
  let control;
  if (type === 'textarea') {
    control = <textarea {...common} rows={rows} value={value ?? ''} onChange={(e) => onChange(e.target.value)} />;
  } else if (type === 'select' || type === 'boolean') {
    const list = type === 'boolean' ? (field.labels || ['Shown', 'Hidden']).map((text, i) => [i === 0, text]) : options.map((o) => (Array.isArray(o) ? o : [o, o]));
    control = (
      <select {...common} value={String(value ?? '')}
        onChange={(e) => onChange(type === 'boolean' ? e.target.value === 'true' : e.target.value)}>
        {list.map(([v, text]) => <option key={String(v)} value={String(v)}>{text}</option>)}
      </select>
    );
  } else if (type === 'image') {
    control = (
      <>
        {value !== null && (preview || current) && <img className="preview" src={preview || current} alt="" />}
        {value === null ? (
          <p className="hint">This photo will be removed when you save.{' '}
            <button type="button" className="btn small" onClick={() => onChange(undefined)}>Undo</button></p>
        ) : (
          <input {...common} required={false} type="file" accept={field.accept || 'image/png,image/jpeg,image/webp'}
            onChange={(e) => onChange(e.target.files[0] || undefined)} />
        )}
        {field.removable && value !== null && (current || preview) && (
          <button type="button" className="btn small danger" onClick={() => onChange(null)}>Remove this photo</button>
        )}
      </>
    );
  } else {
    control = (
      <input {...common} type={type} value={value ?? ''} placeholder={field.placeholder}
        step={type === 'number' ? (field.step || '1') : undefined} min={type === 'number' ? (field.min ?? '0') : undefined} max={type === 'number' ? field.max : undefined}
        onChange={(e) => onChange(e.target.value)} />
    );
  }

  return (
    <div className={wide || type === 'textarea' || type === 'image' ? 'field wide' : 'field'}>
      <label htmlFor={id}>{label}{required && <span aria-hidden="true"> *</span>}</label>
      {control}
      {error && <span className="field-error" id={`${id}-error`}>{error}</span>}
    </div>
  );
}
