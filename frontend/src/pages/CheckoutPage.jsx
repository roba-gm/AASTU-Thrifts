import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Phone } from 'lucide-react';
import api from '../api/client';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { extractErrorMessage, formatETB } from '../utils/format';

export default function CheckoutPage() {
  const { user } = useAuth();
  const { cart, fetchCart } = useCart();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    customer_name: user?.full_name || '',
    customer_phone: user?.phone_number || '',
    campus_location: user?.default_campus_location || '',
    fulfillment_method: 'campus_delivery',
    payment_method: 'telebirr',
    additional_notes: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  if (cart.items.length === 0) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <SEO title="Checkout" canonicalPath="/checkout" />
        <h1 className="font-display text-3xl font-bold text-navy">Nothing to Check Out</h1>
        <p className="mt-2 text-sm text-gray-600">Add an item to your bag before checking out.</p>
        <Link to="/shop" className="btn-primary mt-6">
          Go to Shop
        </Link>
      </div>
    );
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      const { data } = await api.post('/orders/', form);
      await fetchCart();
      navigate(`/orders/${data.id}`, { state: { newlyCreated: true } });
    } catch (err) {
      setError(extractErrorMessage(err, 'Could not place order. Please review your details.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <SEO title="Checkout" canonicalPath="/checkout" />
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <h1 className="font-display text-3xl font-bold text-navy">Campus Checkout</h1>
        <p className="mt-1 text-sm text-gray-600">
          Free delivery in AASTU campus. Your items are reserved upon order submission.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 grid gap-8 lg:grid-cols-12">
          <div className="space-y-6 rounded-lg border border-lightgray bg-white p-6 lg:col-span-7">
            {error && (
              <div className="rounded-md border border-terracotta bg-terracotta-soft px-4 py-3 text-sm text-navy">
                {error}
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">Full Name</label>
              <input
                type="text"
                required
                value={form.customer_name}
                onChange={(e) => setForm({ ...form, customer_name: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">Phone Number</label>
              <input
                type="tel"
                required
                placeholder="0911223344"
                value={form.customer_phone}
                onChange={(e) => setForm({ ...form, customer_phone: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">
                Fulfillment Preference
              </label>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="flex cursor-pointer items-center gap-2.5 rounded-md border border-lightgray p-3 text-sm">
                  <input
                    type="radio"
                    name="fulfillment_method"
                    value="campus_delivery"
                    checked={form.fulfillment_method === 'campus_delivery'}
                    onChange={(e) => setForm({ ...form, fulfillment_method: e.target.value })}
                  />
                  <span>Campus Delivery (Free)</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2.5 rounded-md border border-lightgray p-3 text-sm">
                  <input
                    type="radio"
                    name="fulfillment_method"
                    value="campus_pickup"
                    checked={form.fulfillment_method === 'campus_pickup'}
                    onChange={(e) => setForm({ ...form, fulfillment_method: e.target.value })}
                  />
                  <span>Campus Pickup (Free)</span>
                </label>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">
                AASTU Campus Location / Dorm Block / Pickup Point
              </label>
              <input
                type="text"
                required
                placeholder="e.g. Block 14 Dormitory or AASTU Main Gate"
                value={form.campus_location}
                onChange={(e) => setForm({ ...form, campus_location: e.target.value })}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">
                Manual Payment Method
              </label>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label className="flex cursor-pointer items-center gap-2.5 rounded-md border border-lightgray p-3 text-sm">
                  <input
                    type="radio"
                    name="payment_method"
                    value="telebirr"
                    checked={form.payment_method === 'telebirr'}
                    onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
                  />
                  <span>Telebirr</span>
                </label>
                <label className="flex cursor-pointer items-center gap-2.5 rounded-md border border-lightgray p-3 text-sm">
                  <input
                    type="radio"
                    name="payment_method"
                    value="bank_transfer"
                    checked={form.payment_method === 'bank_transfer'}
                    onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
                  />
                  <span>Bank Transfer (CBE / Awash Bank)</span>
                </label>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-navy">
                Additional Instructions (Optional)
              </label>
              <textarea
                rows={3}
                value={form.additional_notes}
                onChange={(e) => setForm({ ...form, additional_notes: e.target.value })}
                placeholder="Preferred meeting time or gate note..."
                className="input-field"
              />
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-lg border border-lightgray bg-cream p-6">
              <h2 className="font-display text-xl font-bold text-navy">Review Order</h2>
              <ul className="mt-4 divide-y divide-lightgray text-sm">
                {cart.items.map((item) => (
                  <li key={item.id} className="flex justify-between py-2.5">
                    <span className="text-charcoal">
                      {item.product.name} x{item.quantity}
                    </span>
                    <span className="font-semibold text-navy">{formatETB(item.line_total)}</span>
                  </li>
                ))}
              </ul>

              <dl className="mt-4 space-y-2 border-t border-lightgray pt-4 text-sm">
                <div className="flex justify-between">
                  <dt className="text-gray-600">Product Subtotal</dt>
                  <dd className="font-semibold text-navy">{formatETB(cart.subtotal)}</dd>
                </div>
                <div className="flex justify-between border-t border-lightgray pt-3 text-base font-bold text-navy">
                  <dt>Final Amount Due</dt>
                  <dd>{formatETB(cart.total_amount)}</dd>
                </div>
              </dl>

              <p className="mt-3 text-xs text-terracotta">
                Free delivery in AASTU campus. Next, you will see payment instructions to upload your
                transfer screenshot.
              </p>

              <button
                type="submit"
                disabled={submitting}
                className="btn-accent mt-6 w-full py-3 text-base"
              >
                {submitting ? 'Placing Order...' : 'Place Order'}
              </button>

              <p className="mt-4 text-center text-xs text-charcoal/80">
                Need help?{' '}
                <a href="tel:+25966710493" className="inline-flex items-center gap-1 font-semibold text-navy hover:text-terracotta">
                  <Phone className="h-3 w-3" /> Call +25966710493
                </a>
              </p>
            </div>
          </div>
        </form>
      </div>
    </>
  );
}
