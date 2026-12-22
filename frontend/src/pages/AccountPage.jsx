import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api/client';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { extractErrorMessage, formatETB } from '../utils/format';

export default function AccountPage() {
  const { user, logout, refreshProfile } = useAuth();
  const navigate = useNavigate();

  const [orders, setOrders] = useState([]);
  const [loadingOrders, setLoadingOrders] = useState(true);
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    phone_number: user?.phone_number || '',
    email: user?.email || '',
    default_campus_location: user?.default_campus_location || '',
  });
  const [profileMsg, setProfileMsg] = useState('');

  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '' });
  const [pwMsg, setPwMsg] = useState('');

  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user.full_name || '',
        phone_number: user.phone_number || '',
        email: user.email || '',
        default_campus_location: user.default_campus_location || '',
      });
    }
  }, [user]);

  useEffect(() => {
    let active = true;
    async function loadOrders() {
      try {
        const { data } = await api.get('/orders/my-orders/');
        if (active) setOrders(data.results || []);
      } catch {
        // Ignore transient errors
      } finally {
        if (active) setLoadingOrders(false);
      }
    }
    loadOrders();
    return () => {
      active = false;
    };
  }, []);

  const handleProfileSave = async (e) => {
    e.preventDefault();
    setProfileMsg('');
    try {
      await api.patch('/accounts/profile/', profileForm);
      await refreshProfile();
      setProfileMsg('Profile updated.');
    } catch (err) {
      setProfileMsg(extractErrorMessage(err, 'Could not update profile.'));
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    setPwMsg('');
    try {
      await api.post('/accounts/password/change/', pwForm);
      setPwForm({ current_password: '', new_password: '' });
      setPwMsg('Password updated.');
    } catch (err) {
      setPwMsg(extractErrorMessage(err, 'Could not change password.'));
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <>
      <SEO title="My Account" canonicalPath="/account" />
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-lightgray pb-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Account
            </p>
            <h1 className="font-display mt-1 text-3xl font-bold text-navy">
              Welcome, {user?.full_name}
            </h1>
          </div>
          <button type="button" onClick={handleLogout} className="btn-outline">
            Sign Out
          </button>
        </div>

        <div className="mt-8 grid gap-8 lg:grid-cols-12">
          {/* Order History */}
          <div className="lg:col-span-7">
            <h2 className="font-display text-2xl font-bold text-navy">Order History</h2>
            {loadingOrders ? (
              <div className="mt-4 h-40 animate-pulse rounded-lg bg-lightgray" />
            ) : orders.length === 0 ? (
              <div className="mt-4 rounded-lg border border-lightgray bg-white p-8 text-center">
                <p className="text-sm text-gray-600">You have not placed any orders yet.</p>
                <Link to="/shop" className="btn-accent mt-4">
                  Start Shopping
                </Link>
              </div>
            ) : (
              <div className="mt-4 space-y-4">
                {orders.map((order) => (
                  <Link
                    key={order.id}
                    to={`/orders/${order.id}`}
                    className="block rounded-lg border border-lightgray bg-white p-5 transition hover:border-navy"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-navy">{order.order_number}</span>
                      <span className="rounded bg-cream px-2.5 py-1 text-xs font-semibold text-navy">
                        {order.order_status_display}
                      </span>
                    </div>
                    <p className="mt-2 text-xs text-gray-600">
                      {order.items.length} {order.items.length === 1 ? 'item' : 'items'} ·{' '}
                      {order.fulfillment_method_display} · {order.campus_location}
                    </p>
                    <div className="mt-3 flex items-center justify-between border-t border-lightgray pt-3 text-sm">
                      <span className="text-gray-600">Total Amount</span>
                      <span className="font-bold text-navy">{formatETB(order.total_amount)}</span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* Profile & Security */}
          <div className="space-y-8 lg:col-span-5">
            <form onSubmit={handleProfileSave} className="space-y-4 rounded-lg border border-lightgray bg-white p-6">
              <h2 className="font-display text-xl font-bold text-navy">Profile Details</h2>
              {profileMsg && <p className="rounded bg-cream p-2.5 text-xs text-navy">{profileMsg}</p>}
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">Full Name</label>
                <input
                  type="text"
                  required
                  value={profileForm.full_name}
                  onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">Phone Number</label>
                <input
                  type="tel"
                  required
                  value={profileForm.phone_number}
                  onChange={(e) => setProfileForm({ ...profileForm, phone_number: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">Email (Optional)</label>
                <input
                  type="email"
                  value={profileForm.email}
                  onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">
                  Default Campus Location
                </label>
                <input
                  type="text"
                  value={profileForm.default_campus_location}
                  onChange={(e) =>
                    setProfileForm({ ...profileForm, default_campus_location: e.target.value })
                  }
                  className="input-field"
                />
              </div>
              <button type="submit" className="btn-primary w-full">
                Save Profile
              </button>
            </form>

            <form onSubmit={handlePasswordChange} className="space-y-4 rounded-lg border border-lightgray bg-cream p-6">
              <h2 className="font-display text-xl font-bold text-navy">Change Password</h2>
              {pwMsg && <p className="rounded bg-white p-2.5 text-xs text-navy">{pwMsg}</p>}
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">Current Password</label>
                <input
                  type="password"
                  required
                  value={pwForm.current_password}
                  onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-navy">New Password</label>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={pwForm.new_password}
                  onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                  className="input-field"
                />
              </div>
              <button type="submit" className="btn-outline w-full">
                Update Password
              </button>
            </form>
          </div>
        </div>
      </div>
    </>
  );
}
