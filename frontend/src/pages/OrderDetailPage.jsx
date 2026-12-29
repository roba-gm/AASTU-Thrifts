import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { Phone } from 'lucide-react';
import api from '../api/client';
import CopyButton from '../components/CopyButton';
import SEO from '../components/SEO';
import { extractErrorMessage, formatETB } from '../utils/format';

export default function OrderDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const newlyCreated = Boolean(location.state?.newlyCreated);

  const [order, setOrder] = useState(null);
  const [paymentInfo, setPaymentInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [method, setMethod] = useState('telebirr');
  const [txRef, setTxRef] = useState('');
  const [screenshot, setScreenshot] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState('');

  const loadOrder = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ordRes, infoRes] = await Promise.all([
        api.get(`/orders/${id}/`),
        api.get('/store-settings/payment-info/'),
      ]);
      setOrder(ordRes.data);
      setMethod(ordRes.data.payment_method || 'telebirr');
      setPaymentInfo(infoRes.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to load order details.'));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadOrder();
  }, [loadOrder]);

  const handlePaymentUpload = async (e) => {
    e.preventDefault();
    if (!screenshot) {
      setSubmitMsg('Please attach a payment screenshot image.');
      return;
    }
    setSubmitting(true);
    setSubmitMsg('');
    try {
      const formData = new FormData();
      formData.append('order_id', order.id);
      formData.append('payment_method', method);
      formData.append('transaction_reference', txRef);
      formData.append('payment_screenshot', screenshot);

      await api.post('/payments/submit/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setSubmitMsg('Payment proof submitted. Our team will verify the transaction shortly.');
      setScreenshot(null);
      await loadOrder();
    } catch (err) {
      setSubmitMsg(extractErrorMessage(err, 'Failed to upload payment proof.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelOrder = async () => {
    try {
      await api.post(`/orders/${order.id}/cancel/`);
      await loadOrder();
    } catch (err) {
      setSubmitMsg(extractErrorMessage(err, 'Could not cancel order.'));
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12">
        <div className="h-64 animate-pulse rounded-lg bg-lightgray" />
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <h1 className="font-display text-2xl font-bold text-navy">{error || 'Order not found'}</h1>
        <Link to="/account" className="btn-primary mt-6">
          Back to My Orders
        </Link>
      </div>
    );
  }

  const payment = order.payment_info;
  const canUploadProof =
    order.order_status !== 'cancelled' &&
    (!payment || payment.payment_status === 'rejected' || payment.payment_status === 'awaiting_payment');

  return (
    <>
      <SEO title={`Order ${order.order_number}`} canonicalPath={`/orders/${order.id}`} />
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        {newlyCreated && (
          <div className="mb-6 rounded-lg border border-navy bg-navy px-5 py-4 text-sm text-offwhite">
            Order <strong>{order.order_number}</strong> created. Complete the manual transfer below and
            upload your screenshot to confirm your reservation.
          </div>
        )}

        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-lightgray pb-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Order Details
            </p>
            <h1 className="font-display mt-1 text-3xl font-bold text-navy">
              {order.order_number}
            </h1>
            <p className="mt-1 text-sm text-gray-600">
              Status: <span className="font-semibold text-navy">{order.order_status_display}</span>
            </p>
          </div>

          {['pending_payment', 'payment_submitted'].includes(order.order_status) && (
            <button type="button" onClick={handleCancelOrder} className="btn-outline text-xs">
              Cancel Order
            </button>
          )}
        </div>

        <div className="mt-8 grid gap-8 md:grid-cols-2">
          {/* Payment Instructions & Upload */}
          <div className="space-y-6">
            {paymentInfo && (
              <div className="rounded-lg border border-lightgray bg-cream p-6">
                <h2 className="font-display text-xl font-bold text-navy">
                  Payment Instructions
                </h2>
                <p className="mt-2 text-sm text-charcoal/85">
                  Transfer exactly <strong>{formatETB(order.total_amount)}</strong> using either
                  option below:
                </p>
                <div className="mt-4 space-y-3 text-sm">
                  <div className="rounded border border-lightgray bg-white p-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-semibold text-navy">Telebirr</p>
                      <CopyButton value={paymentInfo.telebirr_number} label="Copy Number" />
                    </div>
                    <p className="mt-1 font-mono text-sm font-medium text-navy select-all">
                      {paymentInfo.telebirr_number}
                    </p>
                    <p className="text-gray-700">Account Name: {paymentInfo.account_name}</p>
                  </div>

                  <div className="rounded border border-lightgray bg-white p-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-semibold text-navy">{paymentInfo.bank_name}</p>
                      <CopyButton value={paymentInfo.account_number} label="Copy Account" />
                    </div>
                    <p className="mt-1 font-mono text-sm font-medium text-navy select-all">
                      {paymentInfo.account_number}
                    </p>
                    <p className="text-gray-700">Account Name: {paymentInfo.account_name}</p>
                  </div>

                  {paymentInfo.secondary_account_number && (
                    <div className="rounded border border-lightgray bg-white p-3">
                      <div className="flex items-center justify-between gap-2">
                        <p className="font-semibold text-navy">
                          {paymentInfo.secondary_bank_name || 'Awash Bank'}
                        </p>
                        <CopyButton value={paymentInfo.secondary_account_number} label="Copy Account" />
                      </div>
                      <p className="mt-1 font-mono text-sm font-medium text-navy select-all">
                        {paymentInfo.secondary_account_number}
                      </p>
                      <p className="text-gray-700">Account Name: {paymentInfo.account_name}</p>
                    </div>
                  )}
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-lightgray pt-3 text-xs text-charcoal/80">
                  <span>Questions about payment or delivery?</span>
                  <a
                    href={`tel:${paymentInfo.store_phone || '+25966710493'}`}
                    className="inline-flex items-center gap-1.5 font-semibold text-terracotta hover:underline"
                  >
                    <Phone className="h-3.5 w-3.5" />
                    Call {paymentInfo.store_phone || '+25966710493'}
                  </a>
                </div>
              </div>
            )}

            {payment && (
              <div className="rounded-lg border border-lightgray bg-white p-5 text-sm">
                <h3 className="font-semibold text-navy">Payment Submission Status</h3>
                <p className="mt-1">
                  Status: <strong className="text-terracotta">{payment.payment_status_display}</strong>
                </p>
                {payment.transaction_reference && (
                  <p className="mt-1 text-gray-600">Reference: {payment.transaction_reference}</p>
                )}
                {payment.rejection_reason && (
                  <p className="mt-2 rounded bg-terracotta-soft p-2.5 text-navy">
                    Note: {payment.rejection_reason}
                  </p>
                )}
              </div>
            )}

            {canUploadProof && (
              <form onSubmit={handlePaymentUpload} className="space-y-4 rounded-lg border border-lightgray bg-white p-6">
                <h2 className="font-display text-xl font-bold text-navy">
                  Upload Payment Screenshot
                </h2>
                {submitMsg && (
                  <p className="rounded bg-cream p-3 text-sm text-navy">{submitMsg}</p>
                )}
                <div>
                  <label className="mb-1 block text-sm font-medium text-navy">Payment Method</label>
                  <select
                    value={method}
                    onChange={(e) => setMethod(e.target.value)}
                    className="input-field"
                  >
                    <option value="telebirr">Telebirr</option>
                    <option value="bank_transfer">Bank Transfer (CBE / Awash Bank)</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-sm font-medium text-navy">
                    Transaction Reference (Optional)
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. FT26350..."
                    value={txRef}
                    onChange={(e) => setTxRef(e.target.value)}
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-sm font-medium text-navy">
                    Payment Screenshot (JPG, PNG, WEBP up to 5 MB)
                  </label>
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.webp"
                    required
                    onChange={(e) => setScreenshot(e.target.files?.[0] || null)}
                    className="block w-full text-sm text-gray-700 file:mr-4 file:rounded-md file:border-0 file:bg-navy file:px-4 file:py-2 file:text-xs file:font-semibold file:text-offwhite hover:file:bg-navy-light"
                  />
                </div>
                <button type="submit" disabled={submitting} className="btn-accent w-full py-2.5">
                  {submitting ? 'Uploading...' : 'Submit Payment Proof'}
                </button>
              </form>
            )}
          </div>

          {/* Order Items & Summary */}
          <div className="space-y-6">
            <div className="rounded-lg border border-lightgray bg-white p-6">
              <h2 className="font-display text-xl font-bold text-navy">Items Ordered</h2>
              <ul className="mt-4 divide-y divide-lightgray text-sm">
                {order.items.map((item) => (
                  <li key={item.id} className="flex justify-between py-3">
                    <span>
                      {item.product_name_snapshot} x{item.quantity}
                    </span>
                    <span className="font-semibold text-navy">{formatETB(item.line_total)}</span>
                  </li>
                ))}
              </ul>
              <dl className="mt-4 space-y-2 border-t border-lightgray pt-4 text-sm">
                <div className="flex justify-between">
                  <dt className="text-gray-600">Product Subtotal</dt>
                  <dd className="font-semibold text-navy">{formatETB(order.subtotal)}</dd>
                </div>
                <div className="flex justify-between border-t border-lightgray pt-3 text-base font-bold text-navy">
                  <dt>Total Amount Due</dt>
                  <dd>{formatETB(order.total_amount)}</dd>
                </div>
              </dl>
              <p className="mt-3 text-xs text-terracotta">Free delivery in AASTU campus</p>
            </div>

            <div className="rounded-lg border border-lightgray bg-cream p-6 text-sm">
              <h3 className="font-semibold text-navy">Fulfillment Details</h3>
              <p className="mt-2 text-gray-700">Customer: {order.customer_name}</p>
              <p className="mt-1 text-gray-700">Phone: {order.customer_phone}</p>
              <p className="mt-1 text-gray-700">Method: {order.fulfillment_method_display}</p>
              <p className="mt-1 text-gray-700">Location: {order.campus_location}</p>
              {order.additional_notes && (
                <p className="mt-1 text-gray-700">Notes: {order.additional_notes}</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
