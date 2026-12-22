import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../utils/format';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    phone_number: '',
    email: '',
    default_campus_location: '',
    password: '',
    password_confirm: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await register(form);
      navigate('/account', { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not create account. Please check your inputs.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <SEO title="Create Account" canonicalPath="/register" />
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rounded-xl border border-lightgray bg-white p-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
            Join AASTU Thrifts
          </p>
          <h1 className="font-display mt-1 text-3xl font-bold text-navy">Create Account</h1>

          {error && (
            <div className="mt-4 rounded-md border border-terracotta bg-terracotta-soft px-4 py-3 text-sm text-navy">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Phone Number</label>
              <input
                type="tel"
                required
                placeholder="0911223344"
                value={form.phone_number}
                onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Email (Optional)</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">
                Default Campus Location (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g. Block 12 Dormitory"
                value={form.default_campus_location}
                onChange={(e) => setForm({ ...form, default_campus_location: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Confirm Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password_confirm}
                onChange={(e) => setForm({ ...form, password_confirm: e.target.value })}
                className="input-field"
              />
            </div>
            <button type="submit" disabled={loading} className="btn-accent w-full py-2.5">
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-gray-600">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-navy hover:text-terracotta">
              Sign In
            </Link>
          </p>
        </div>
      </div>
    </>
  );
}
