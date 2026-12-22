import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ArrowRight, CheckCircle2, ShieldCheck, Truck } from 'lucide-react';
import api from '../api/client';
import ProductCard from '../components/ProductCard';
import SEO from '../components/SEO';

export default function HomePage() {
  const { hash } = useLocation();
  const [featured, setFeatured] = useState([]);
  const [newArrivals, setNewArrivals] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (hash === '#categories') {
      const el = document.getElementById('categories');
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    }
  }, [hash, categories.length]);

  useEffect(() => {
    let active = true;
    async function loadHome() {
      try {
        const [featRes, newRes, catRes] = await Promise.all([
          api.get('/products/', { params: { featured: true, availability: 'available', page_size: 4 } }),
          api.get('/products/', { params: { availability: 'available', ordering: '-created_at', page_size: 8 } }),
          api.get('/categories/'),
        ]);
        if (!active) return;
        setFeatured(featRes.data.results || []);
        setNewArrivals(newRes.data.results || []);
        setCategories(catRes.data || []);
      } catch {
        // Keep graceful empty state if API is offline
      } finally {
        if (active) setLoading(false);
      }
    }
    loadHome();
    return () => {
      active = false;
    };
  }, []);

  const orgSchema = {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'Organization',
        name: 'AASTU Thrifts',
        slogan: 'More Style, Less Spending.',
        url: 'https://aastuthrifts.com',
        areaServed: 'Addis Ababa Science and Technology University, Addis Ababa, Ethiopia',
      },
      {
        '@type': 'WebSite',
        name: 'AASTU Thrifts',
        url: 'https://aastuthrifts.com',
      },
    ],
  };

  return (
    <>
      <SEO
        title="Curated Campus Vintage Clothing"
        description="AASTU Thrifts brings handpicked vintage and thrift fashion to AASTU students. More Style, Less Spending. Free delivery in AASTU campus."
        canonicalPath="/"
        structuredData={orgSchema}
      />

      {/* Editorial Hero */}
      <section className="border-b border-lightgray bg-cream">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-14 sm:px-6 md:grid-cols-12 md:py-20 lg:px-8">
          <div className="md:col-span-7">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-terracotta">
              Addis Ababa Science and Technology University
            </p>
            <h1 className="font-display mt-3 text-4xl font-bold leading-tight text-navy sm:text-5xl lg:text-6xl">
              More Style, Less Spending.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-charcoal/80 sm:text-lg">
              One-of-a-kind vintage outerwear, relaxed denim, and everyday campus essentials—curated
              for AASTU students with free delivery in AASTU campus.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/shop" className="btn-accent gap-2 px-6 py-3 text-base">
                Shop Now <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/about" className="btn-outline px-6 py-3 text-base">
                How It Works
              </Link>
            </div>
          </div>

          <div className="md:col-span-5">
            <div className="rounded-xl border border-navy/15 bg-navy p-8 text-offwhite">
              <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
                Campus Standard
              </p>
              <h2 className="font-display mt-2 text-2xl font-semibold">
                Single-Piece Vintage Curation
              </h2>
              <ul className="mt-6 space-y-4 text-sm text-lightgray">
                <li className="flex items-start gap-3">
                  <Truck className="mt-0.5 h-5 w-5 shrink-0 text-terracotta" />
                  <span>Free delivery in AASTU campus or quick pickup at Main Gate & Student Lounge.</span>
                </li>
                <li className="flex items-start gap-3">
                  <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-terracotta" />
                  <span>Verified Telebirr & Bank Transfer checkout with instant item reservation.</span>
                </li>
                <li className="flex items-start gap-3">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-terracotta" />
                  <span>Each garment is inspected, measured, and priced transparently in ETB.</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Categories */}
      {categories.length > 0 && (
        <section id="categories" className="mx-auto max-w-7xl px-4 pt-14 sm:px-6 lg:px-8">
          <div className="flex items-end justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
                Browse By
              </p>
              <h2 className="font-display mt-1 text-2xl font-bold text-navy sm:text-3xl">
                Popular Categories
              </h2>
            </div>
            <Link to="/shop" className="text-sm font-medium text-navy hover:text-terracotta">
              View All
            </Link>
          </div>
          <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-6">
            {categories.map((cat) => (
              <Link
                key={cat.id}
                to={`/shop?category=${cat.slug}`}
                className="rounded-lg border border-lightgray bg-white p-5 transition hover:border-navy"
              >
                <h3 className="font-display text-lg font-semibold text-navy">{cat.name}</h3>
                <p className="mt-1 text-xs text-gray-500">
                  {cat.product_count} {cat.product_count === 1 ? 'piece' : 'pieces'} available
                </p>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Featured Products */}
      <section className="mx-auto max-w-7xl px-4 pt-14 sm:px-6 lg:px-8">
        <div className="flex items-end justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Editor Picks
            </p>
            <h2 className="font-display mt-1 text-2xl font-bold text-navy sm:text-3xl">
              Featured Pieces
            </h2>
          </div>
          <Link to="/shop?featured=true" className="text-sm font-medium text-navy hover:text-terracotta">
            See Featured
          </Link>
        </div>

        {loading ? (
          <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-56 animate-pulse rounded-md bg-lightgray sm:h-80 sm:rounded-lg" />
            ))}
          </div>
        ) : featured.length > 0 ? (
          <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
            {featured.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        ) : (
          <p className="mt-6 text-sm text-gray-600">
            New featured drops are being curated. Explore the full shop for available pieces.
          </p>
        )}
      </section>

      {/* New Arrivals */}
      <section className="mx-auto max-w-7xl px-4 pt-16 sm:px-6 lg:px-8">
        <div className="flex items-end justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Fresh Drop
            </p>
            <h2 className="font-display mt-1 text-2xl font-bold text-navy sm:text-3xl">
              New Arrivals
            </h2>
          </div>
          <Link to="/shop" className="text-sm font-medium text-navy hover:text-terracotta">
            Shop All
          </Link>
        </div>

        {!loading && newArrivals.length > 0 && (
          <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
            {newArrivals.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </section>

      {/* Editorial About Banner */}
      <section className="mx-auto max-w-7xl px-4 pt-16 sm:px-6 lg:px-8">
        <div className="rounded-xl border border-lightgray bg-cream p-8 sm:p-12">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Why AASTU Thrifts
            </p>
            <h2 className="font-display mt-2 text-2xl font-bold text-navy sm:text-3xl">
              Sustainable Campus Style Without Retail Markups
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-charcoal/80 sm:text-base">
              Every piece in our collection is selected for fabric quality, fit, and character—and
              delivered free anywhere inside the AASTU campus.
            </p>
            <Link to="/about" className="btn-primary mt-6">
              Read Our Story
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
