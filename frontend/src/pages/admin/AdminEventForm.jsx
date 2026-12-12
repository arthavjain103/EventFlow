import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, CalendarPlus, Check, Save } from 'lucide-react';
import Button from '../../components/Button';
import { FormInput, FormSelect, FormTextarea } from '../../components/Forms';
import { ErrorState } from '../../components/States';
import { useToast } from '../../context/ToastContext';
import { CATEGORY_IMAGES, CATEGORY_NAMES, imageFallback } from '../../data/categories';
import { api } from '../../lib/api';
import { cx, parseRupeesToPaise, toLocalInputValue } from '../../lib/format';

const PRESET_IMAGES = [
  ...Object.values(CATEGORY_IMAGES),
  'https://images.unsplash.com/photo-1501281668745-f7f57925c3b4?auto=format&fit=crop&w=1200&q=80',
  'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=1200&q=80',
];

const EMPTY = {
  event_code: '',
  name: '',
  venue: '',
  category: 'Concerts',
  description: '',
  image_url: '',
  starts_at: '',
  price_rupees: '',
  seats_available: '',
};

export default function AdminEventForm() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const toast = useToast();

  const [values, setValues] = useState(EMPTY);
  const [loadingEvent, setLoadingEvent] = useState(isEdit);
  const [loadError, setLoadError] = useState(null);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!isEdit) return;
    let cancelled = false;
    (async () => {
      try {
        const event = await api.events.get(id);
        if (cancelled) return;
        setValues({
          event_code: event.event_code || '',
          name: event.name || '',
          venue: event.venue || '',
          category: event.category || 'Concerts',
          description: event.description || '',
          image_url: event.image_url || '',
          starts_at: toLocalInputValue(event.starts_at),
          price_rupees: String((event.ticket_price || 0) / 100),
          seats_available: String(event.seats_available ?? ''),
        });
      } catch (err) {
        if (!cancelled) setLoadError(err);
      } finally {
        if (!cancelled) setLoadingEvent(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [id, isEdit]);

  const set = (key) => (e) => setValues((v) => ({ ...v, [key]: e.target.value }));

  const validate = () => {
    const next = {};
    const code = values.event_code.trim();
    if (!code) next.event_code = 'Event code is required.';
    else if (code.length > 50) next.event_code = 'Event code must be 50 characters or fewer.';
    else if (!/^[A-Za-z0-9][A-Za-z0-9-_]*$/.test(code))
      next.event_code = 'Use letters, digits, hyphens or underscores only.';
    if (!values.name.trim()) next.name = 'Event name is required.';
    if (!values.venue.trim()) next.venue = 'Venue is required.';
    if (!values.category) next.category = 'Pick a category.';
    if (!values.starts_at) next.starts_at = 'Start date and time are required.';
    else if (new Date(values.starts_at).getTime() <= Date.now())
      next.starts_at = 'Start time must be in the future.';

    const price = parseRupeesToPaise(values.price_rupees);
    if (values.price_rupees === '' || Number.isNaN(price)) next.price_rupees = 'Enter a ticket price (₹0 for free events).';

    const seats = Number(values.seats_available);
    if (values.seats_available === '' || !Number.isInteger(seats) || seats < 0)
      next.seats_available = 'Enter a whole number of seats (0 or more).';

    const img = values.image_url.trim();
    if (img && !/^https?:\/\/.+/i.test(img)) next.image_url = 'Enter a valid http(s) image URL, or pick a preset below.';

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!validate()) return;

    const payload = {
      event_code: values.event_code.trim(),
      name: values.name.trim(),
      venue: values.venue.trim(),
      category: values.category,
      description: values.description.trim() || null,
      image_url: values.image_url.trim() || null,
      starts_at: new Date(values.starts_at).toISOString(),
      ticket_price: parseRupeesToPaise(values.price_rupees),
      seats_available: Number(values.seats_available),
    };

    setSaving(true);
    try {
      if (isEdit) {
        await api.events.update(id, payload);
        toast.success(`Updated “${payload.name}”.`);
      } else {
        await api.events.create(payload);
        toast.success(`Created “${payload.name}” — it is now live for booking.`);
      }
      navigate('/admin/events');
    } catch (err) {
      if (err.code === 'EVENT_CODE_EXISTS') {
        setErrors((prev) => ({ ...prev, event_code: err.message }));
      }
      setFormError(err.message || 'Could not save this event. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  if (isEdit && loadingEvent) {
    return (
      <div role="status" aria-label="Loading event" className="max-w-3xl space-y-3">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="h-14 animate-pulse rounded-2xl bg-cream-200" />
        ))}
      </div>
    );
  }

  if (isEdit && loadError) {
    return (
      <ErrorState
        title="We couldn't load this event"
        message={loadError.message}
        onRetry={() => navigate('/admin/events')}
      />
    );
  }

  return (
    <div className="max-w-3xl">
      <Link to="/admin/events" className="inline-flex items-center gap-1.5 text-sm font-bold text-ink-700 transition hover:text-brand-600">
        <ArrowLeft className="h-4 w-4" aria-hidden /> Manage events
      </Link>
      <h2 className="mt-3 text-2xl font-extrabold tracking-tight text-ink-900">
        {isEdit ? 'Edit Event' : 'Add Event'}
      </h2>
      <p className="mt-1 text-sm text-ink-500">
        {isEdit
          ? 'Changes apply immediately. Raising seats_available here bypasses add-seats — existing bookings keep their booked price.'
          : 'The event goes live for booking as soon as you save it.'}
      </p>

      <form onSubmit={submit} noValidate className="mt-6 space-y-5 rounded-3xl border border-ink-900/5 bg-white p-6 shadow-card sm:p-7">
        {formError && (
          <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800">
            {formError}
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <FormInput
            label="Event code"
            placeholder="e.g. SUMMER-FEST-26"
            value={values.event_code}
            onChange={set('event_code')}
            error={errors.event_code}
            hint="Unique identifier — letters, digits, hyphens, underscores."
          />
          <FormInput
            label="Event name"
            placeholder="Summer Sound Fest"
            value={values.name}
            onChange={set('name')}
            error={errors.name}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormInput
            label="Venue"
            placeholder="City Arena, Bengaluru"
            value={values.venue}
            onChange={set('venue')}
            error={errors.venue}
          />
          <FormSelect label="Category" value={values.category} onChange={set('category')} error={errors.category}>
            {CATEGORY_NAMES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </FormSelect>
        </div>

        <FormTextarea
          label="Description"
          rows={4}
          placeholder="What should fans expect? Line-up, format, doors time, age guidance…"
          value={values.description}
          onChange={set('description')}
          error={errors.description}
          hint="Shown on the event page. Leave empty to use a category blurb."
        />

        <div>
          <FormInput
            label="Event image URL"
            type="url"
            placeholder="https://… (or pick a preset below)"
            value={values.image_url}
            onChange={set('image_url')}
            error={errors.image_url}
            hint="Optional. Without one, a category image is used automatically."
          />
          <div className="mt-3 grid grid-cols-3 gap-2 sm:grid-cols-6" role="group" aria-label="Preset cover images">
            {PRESET_IMAGES.map((url) => {
              const selected = values.image_url === url;
              return (
                <button
                  key={url}
                  type="button"
                  onClick={() => setValues((v) => ({ ...v, image_url: url }))}
                  aria-pressed={selected}
                  aria-label={selected ? 'Preset image selected' : 'Use this preset image'}
                  className={cx(
                    'relative aspect-[4/3] overflow-hidden rounded-xl ring-offset-2 transition',
                    selected ? 'ring-2 ring-brand-500' : 'hover:ring-2 hover:ring-ink-900/25',
                  )}
                >
                  <img
                    src={url}
                    alt=""
                    loading="lazy"
                    onError={(e) => {
                      e.currentTarget.src = imageFallback(url);
                    }}
                    className="h-full w-full object-cover"
                  />
                  {selected && (
                    <span className="absolute right-1 top-1 flex h-5 w-5 items-center justify-center rounded-full bg-brand-500 text-white">
                      <Check className="h-3 w-3" aria-hidden />
                    </span>
                  )}
                </button>
              );
            })}
          </div>
          {values.image_url.trim() && (
            <img
              src={values.image_url.trim()}
              alt="Selected event cover preview"
              onError={(e) => {
                e.currentTarget.src = imageFallback(values.event_code || 'preview');
              }}
              className="mt-3 aspect-[16/7] w-full rounded-2xl object-cover"
            />
          )}
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <FormInput
            label="Start date & time"
            type="datetime-local"
            value={values.starts_at}
            onChange={set('starts_at')}
            error={errors.starts_at}
          />
          <FormInput
            label="Ticket price (₹)"
            type="number"
            min="0"
            step="0.01"
            inputMode="decimal"
            placeholder="799"
            value={values.price_rupees}
            onChange={set('price_rupees')}
            error={errors.price_rupees}
            hint="0 = free event."
          />
          <FormInput
            label={isEdit ? 'Seats available' : 'Initial seats'}
            type="number"
            min="0"
            step="1"
            inputMode="numeric"
            placeholder="150"
            value={values.seats_available}
            onChange={set('seats_available')}
            error={errors.seats_available}
          />
        </div>

        <div className="flex flex-col-reverse gap-2 border-t border-ink-900/10 pt-5 sm:flex-row sm:justify-end">
          <Link to="/admin/events">
            <Button type="button" variant="outline" className="w-full sm:w-auto">
              Cancel
            </Button>
          </Link>
          <Button type="submit" loading={saving} className="sm:min-w-44">
            {isEdit ? <Save className="h-4 w-4" aria-hidden /> : <CalendarPlus className="h-4 w-4" aria-hidden />}
            {isEdit ? 'Save changes' : 'Create event'}
          </Button>
        </div>
      </form>
    </div>
  );
}
