import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage } from '../utils/format';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from || '/account';

  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await login(phone, password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Invalid phone number or password.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <SEO title="Sign In" canonicalPath="/login" />
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rounded-xl border border-lightgray bg-white p-8">
          <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
            AASTU Thrifts
          </p>
          <h1 className="font-display mt-1 text-3xl font-bold text-navy">Sign In</h1>

          {error && (
            <div className="mt-4 rounded-md border border-terracotta bg-terracotta-soft px-4 py-3 text-sm text-navy">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Phone Number</label>
              <input
                type="tel"
                required
                placeholder="0911223344"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-navy">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field"
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-6 flex items-center justify-between text-xs text-gray-600">
            <Link to="/forgot-password" className="text-navy hover:text-terracotta">
              Forgot password?
            </Link>
            <Link to="/register" className="font-semibold text-terracotta hover:underline">
              Create an account
            </Link>
          </div>
        </div>
      </div>
    </>
  );
}
