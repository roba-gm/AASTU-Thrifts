import { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../api/client';
import SEO from '../components/SEO';
import { extractErrorMessage } from '../utils/format';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');
    try {
      const { data } = await api.post('/accounts/password/reset/', { email });
      setMessage(data.detail);
    } catch (err) {
      setMessage(extractErrorMessage(err, 'Unable to process password reset request.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <SEO title="Reset Password" canonicalPath="/forgot-password" />
      <div className="mx-auto max-w-md px-4 py-14">
        <div className="rounded-xl border border-lightgray bg-white p-8">
          <h1 className="font-display text-2xl font-bold text-navy">Reset Password</h1>
          <p className="mt-2 text-sm text-gray-600">
            Enter the email address associated with your account to receive reset instructions.
          </p>
          {message && <p className="mt-4 rounded bg-cream p-3 text-sm text-navy">{message}</p>}
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <input
              type="email"
              required
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input-field"
            />
            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
              {loading ? 'Sending...' : 'Send Reset Link'}
            </button>
          </form>
          <Link to="/login" className="mt-5 block text-center text-xs text-navy hover:text-terracotta">
            Back to Sign In
          </Link>
        </div>
      </div>
    </>
  );
}
