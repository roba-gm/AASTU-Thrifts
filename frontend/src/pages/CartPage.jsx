import { Link, useNavigate } from 'react-router-dom';
import { Trash2 } from 'lucide-react';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { formatETB } from '../utils/format';

export default function CartPage() {
  const { isAuthenticated } = useAuth();
  const { cart, loading, removeItem } = useCart();
  const navigate = useNavigate();

  if (!isAuthenticated) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <SEO title="Shopping Bag" canonicalPath="/cart" />
        <h1 className="font-display text-3xl font-bold text-navy">Your Shopping Bag</h1>
        <p className="mt-3 text-sm text-gray-600">
          Sign in to reserve vintage items and proceed to campus checkout.
        </p>
        <Link to="/login" state={{ from: '/cart' }} className="btn-primary mt-6">
          Sign In to Continue
        </Link>
      </div>
    );
  }

  return (
    <>
      <SEO title="Shopping Bag" canonicalPath="/cart" />
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        <h1 className="font-display text-3xl font-bold text-navy">Shopping Bag</h1>
        <p className="mt-1 text-sm text-gray-600">Free delivery in AASTU campus</p>

        {loading ? (
          <div className="mt-8 h-48 animate-pulse rounded-lg bg-lightgray" />
        ) : cart.items.length === 0 ? (
          <div className="mt-8 rounded-lg border border-lightgray bg-white p-12 text-center">
            <h2 className="font-display text-xl font-semibold text-navy">Your bag is empty</h2>
            <p className="mt-2 text-sm text-gray-600">
              Explore curated vintage clothing before unique pieces sell out.
            </p>
            <Link to="/shop" className="btn-accent mt-5">
              Browse Shop
            </Link>
          </div>
        ) : (
          <div className="mt-8 grid gap-8 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-8">
              {cart.items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-4 rounded-lg border border-lightgray bg-white p-4"
                >
                  <div className="flex items-center gap-4">
                    <div className="h-20 w-16 shrink-0 overflow-hidden rounded bg-cream">
                      {item.product.primary_image?.image_url ? (
                        <img
                          src={item.product.primary_image.image_url}
                          alt={item.product.name}
                          className="h-full w-full object-cover"
                        />
                      ) : (
                        <div className="flex h-full w-full items-center justify-center px-1 text-center text-xs font-semibold text-navy">
                          {item.product.size || item.product.brand || item.product.category?.name}
                        </div>
                      )}
                    </div>
                    <div>
                      <Link
                        to={`/products/${item.product.slug}`}
                        className="font-semibold text-navy hover:text-terracotta"
                      >
                        {item.product.name}
                      </Link>
                      <p className="mt-1 text-xs text-gray-600">
                        {[
                          item.product.size ? `Size ${item.product.size}` : null,
                          item.product.condition_display,
                          `Qty ${item.quantity}`,
                        ]
                          .filter(Boolean)
                          .join(' · ')}
                      </p>
                      <p className="mt-1 text-sm font-bold text-navy">{formatETB(item.line_total)}</p>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => removeItem(item.id)}
                    aria-label={`Remove ${item.product.name}`}
                    className="rounded p-2 text-gray-500 transition hover:bg-terracotta-soft hover:text-terracotta"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <div className="lg:col-span-4">
              <div className="rounded-lg border border-lightgray bg-cream p-6">
                <h2 className="font-display text-xl font-bold text-navy">Order Summary</h2>
                <dl className="mt-4 space-y-3 border-t border-lightgray pt-4 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-gray-600">Product Subtotal</dt>
                    <dd className="font-semibold text-navy">{formatETB(cart.subtotal)}</dd>
                  </div>
                  <div className="flex justify-between border-t border-lightgray pt-3 text-base font-bold text-navy">
                    <dt>Total Amount Due</dt>
                    <dd>{formatETB(cart.total_amount)}</dd>
                  </div>
                </dl>
                <p className="mt-3 text-xs text-terracotta">
                  Delivery within AASTU campus is free.
                </p>
                <button
                  type="button"
                  onClick={() => navigate('/checkout')}
                  className="btn-accent mt-6 w-full py-3"
                >
                  Proceed to Checkout
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
