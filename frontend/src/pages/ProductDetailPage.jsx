import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Check, ShoppingBag } from 'lucide-react';
import api from '../api/client';
import ProductCard from '../components/ProductCard';
import SEO from '../components/SEO';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import { extractErrorMessage, formatETB } from '../utils/format';

export default function ProductDetailPage() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const { addToCart } = useCart();

  const [product, setProduct] = useState(null);
  const [selectedImage, setSelectedImage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      setFeedback('');
      setSelectedImage(0);
      try {
        const { data } = await api.get(`/products/${slug}/`);
        if (active) setProduct(data);
      } catch {
        if (active) setError('Product not found or unavailable.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [slug]);

  const handleAddToCart = async () => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: `/products/${slug}` } });
      return;
    }
    setAdding(true);
    setFeedback('');
    try {
      await addToCart(product.id, 1);
      setFeedback('Added to your bag.');
    } catch (err) {
      setFeedback(extractErrorMessage(err, 'Could not add item to bag.'));
    } finally {
      setAdding(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="h-96 animate-pulse rounded-xl bg-lightgray" />
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 text-center">
        <h1 className="font-display text-2xl font-bold text-navy">{error || 'Product not found'}</h1>
        <Link to="/shop" className="btn-primary mt-6">
          Back to Shop
        </Link>
      </div>
    );
  }

  const images = product.images || [];
  const activeImg = images[selectedImage];
  const isAvailable = product.availability_status === 'available' && product.stock_quantity > 0;

  const siteUrl = (
    import.meta.env.VITE_SITE_URL || 'https://aastu-thrifts-web-g848.onrender.com'
  ).replace(/\/+$/, '');

  const productSchema = {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'BreadcrumbList',
        itemListElement: [
          { '@type': 'ListItem', position: 1, name: 'Home', item: `${siteUrl}/` },
          { '@type': 'ListItem', position: 2, name: 'Shop', item: `${siteUrl}/shop` },
          { '@type': 'ListItem', position: 3, name: product.name },
        ],
      },
      {
        '@type': 'Product',
        name: product.name,
        description: product.description,
        image: activeImg?.image_url ? [activeImg.image_url] : undefined,
        category: product.category?.name,
        brand: product.brand ? { '@type': 'Brand', name: product.brand } : undefined,
        color: product.color || undefined,
      },
    ],
  };

  return (
    <>
      <SEO
        title={product.name}
        description={product.description?.slice(0, 155)}
        canonicalPath={`/products/${product.slug}`}
        ogType="product"
        ogImage={activeImg?.image_url || undefined}
        structuredData={productSchema}
      />

      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <Link to="/shop" className="inline-flex items-center gap-1.5 text-sm font-medium text-navy hover:text-terracotta">
          <ArrowLeft className="h-4 w-4" /> Back to Shop
        </Link>

        <div className="mt-6 grid gap-10 lg:grid-cols-12">
          {/* Gallery */}
          <div className="lg:col-span-6">
            <div className="aspect-[4/5] overflow-hidden rounded-xl border border-lightgray bg-cream">
              {activeImg ? (
                <img
                  src={activeImg.image_url}
                  alt={activeImg.alt_text || product.name}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center p-8 text-center">
                  <span className="font-display text-2xl font-bold text-navy">{product.name}</span>
                  <span className="mt-2 text-sm text-terracotta">{product.category?.name}</span>
                </div>
              )}
            </div>

            {images.length > 1 && (
              <div className="mt-4 flex gap-3 overflow-x-auto pb-1">
                {images.map((img, idx) => (
                  <button
                    key={img.id}
                    type="button"
                    onClick={() => setSelectedImage(idx)}
                    className={`h-20 w-20 shrink-0 overflow-hidden rounded-md border-2 ${
                      selectedImage === idx ? 'border-terracotta' : 'border-lightgray'
                    }`}
                  >
                    <img src={img.image_url} alt={img.alt_text || product.name} className="h-full w-full object-cover" />
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Info */}
          <div className="lg:col-span-6">
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              {product.category?.name}
            </p>
            <h1 className="font-display mt-2 text-3xl font-bold text-navy sm:text-4xl">
              {product.name}
            </h1>

            <div className="mt-4 flex items-center gap-4">
              <span className="text-2xl font-bold text-navy">{formatETB(product.price)}</span>
              <span
                className={`rounded px-2.5 py-1 text-xs font-semibold uppercase tracking-wide ${
                  isAvailable
                    ? 'bg-navy text-offwhite'
                    : product.availability_status === 'reserved'
                    ? 'bg-terracotta text-white'
                    : 'bg-charcoal text-offwhite'
                }`}
              >
                {product.availability_display}
              </span>
            </div>

            <p className="mt-6 text-sm leading-relaxed text-charcoal/85 sm:text-base">
              {product.description}
            </p>

            <dl className="mt-6 grid grid-cols-2 gap-4 rounded-lg border border-lightgray bg-cream p-4 text-sm">
              {product.brand && (
                <div>
                  <dt className="text-xs uppercase tracking-wider text-gray-500">Brand</dt>
                  <dd className="mt-0.5 font-semibold text-navy">{product.brand}</dd>
                </div>
              )}
              {product.size && (
                <div>
                  <dt className="text-xs uppercase tracking-wider text-gray-500">Size</dt>
                  <dd className="mt-0.5 font-semibold text-navy">{product.size}</dd>
                </div>
              )}
              {product.color && (
                <div>
                  <dt className="text-xs uppercase tracking-wider text-gray-500">Color</dt>
                  <dd className="mt-0.5 font-semibold text-navy">{product.color}</dd>
                </div>
              )}
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">Condition</dt>
                <dd className="mt-0.5 font-semibold text-navy">{product.condition_display}</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-gray-500">Delivery</dt>
                <dd className="mt-0.5 font-semibold text-terracotta">Free in AASTU campus</dd>
              </div>
              {product.measurements && (
                <div className="col-span-2 border-t border-lightgray pt-3">
                  <dt className="text-xs uppercase tracking-wider text-gray-500">Measurements</dt>
                  <dd className="mt-0.5 font-medium text-navy">{product.measurements}</dd>
                </div>
              )}
            </dl>

            <div className="mt-8 space-y-3">
              <button
                type="button"
                disabled={!isAvailable || adding}
                onClick={handleAddToCart}
                className="btn-accent w-full gap-2 py-3 text-base"
              >
                <ShoppingBag className="h-4 w-4" />
                {!isAvailable
                  ? `Currently ${product.availability_display}`
                  : adding
                  ? 'Adding...'
                  : 'Add to Bag'}
              </button>

              {feedback && (
                <div className="flex items-center justify-between rounded-md border border-navy/20 bg-cream px-4 py-2.5 text-sm text-navy">
                  <span className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-terracotta" /> {feedback}
                  </span>
                  <Link to="/cart" className="font-semibold text-terracotta hover:underline">
                    View Bag
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Related Products */}
        {product.related_products?.length > 0 && (
          <section className="mt-16 border-t border-lightgray pt-12">
            <h2 className="font-display text-2xl font-bold text-navy">Related Pieces</h2>
            <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
              {product.related_products.map((item) => (
                <ProductCard key={item.id} product={item} />
              ))}
            </div>
          </section>
        )}
      </div>
    </>
  );
}
