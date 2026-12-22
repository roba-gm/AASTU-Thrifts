import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '../api/client';
import ProductCard from '../components/ProductCard';
import SEO from '../components/SEO';

const CONDITIONS = [
  { value: '', label: 'All Conditions' },
  { value: 'like_new', label: 'Like New' },
  { value: 'excellent', label: 'Excellent' },
  { value: 'good', label: 'Good' },
  { value: 'vintage_wear', label: 'Vintage Wear' },
];

export default function ShopPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [count, setCount] = useState(0);

  const search = searchParams.get('search') || '';
  const category = searchParams.get('category') || '';
  const size = searchParams.get('size') || '';
  const condition = searchParams.get('condition') || '';
  const minPrice = searchParams.get('min_price') || '';
  const maxPrice = searchParams.get('max_price') || '';
  const ordering = searchParams.get('ordering') || '-created_at';
  const availability = searchParams.get('availability') || '';

  const updateFilter = (key, value) => {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next);
  };

  const resetFilters = () => {
    setSearchParams({});
  };

  const fetchProducts = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = { ordering };
      if (search) params.search = search;
      if (category) params.category = category;
      if (size) params.size = size;
      if (condition) params.condition = condition;
      if (minPrice) params.min_price = minPrice;
      if (maxPrice) params.max_price = maxPrice;
      if (availability) params.availability = availability;

      const [prodRes, catRes] = await Promise.all([
        api.get('/products/', { params }),
        api.get('/categories/'),
      ]);
      setProducts(prodRes.data.results || []);
      setCount(prodRes.data.count || 0);
      setCategories(catRes.data || []);
    } catch {
      setError('Unable to load products right now. Please try again.');
    } finally {
      setLoading(false);
    }
  }, [search, category, size, condition, minPrice, maxPrice, ordering, availability]);

  useEffect(() => {
    fetchProducts();
  }, [fetchProducts]);

  return (
    <>
      <SEO
        title="Shop Vintage Clothing"
        description="Browse curated vintage jackets, shirts, trousers, and accessories at AASTU Thrifts. Filter by category, size, condition, and price."
        canonicalPath="/shop"
      />

      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-4 border-b border-lightgray pb-6 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">
              Catalog
            </p>
            <h1 className="font-display mt-1 text-3xl font-bold text-navy sm:text-4xl">
              Shop Vintage Pieces
            </h1>
            <p className="mt-1 text-sm text-gray-600">
              {count} {count === 1 ? 'item' : 'items'} found — Free delivery in AASTU campus
            </p>
          </div>

          <div className="flex items-center gap-3">
            <label htmlFor="sort-select" className="text-xs font-medium uppercase tracking-wider text-gray-600">
              Sort
            </label>
            <select
              id="sort-select"
              value={ordering}
              onChange={(e) => updateFilter('ordering', e.target.value)}
              className="input-field w-44 py-2"
            >
              <option value="-created_at">Newest First</option>
              <option value="price">Price: Low to High</option>
              <option value="-price">Price: High to Low</option>
            </select>
          </div>
        </div>

        {/* Filters */}
        <div className="mt-6 grid grid-cols-1 gap-3 rounded-lg border border-lightgray bg-cream p-4 sm:grid-cols-2 lg:grid-cols-6">
          <input
            type="search"
            value={search}
            onChange={(e) => updateFilter('search', e.target.value)}
            placeholder="Search by name..."
            aria-label="Filter by product name"
            className="input-field"
          />
          <select
            value={category}
            onChange={(e) => updateFilter('category', e.target.value)}
            aria-label="Filter by category"
            className="input-field"
          >
            <option value="">All Categories</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.slug}>
                {cat.name}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={size}
            onChange={(e) => updateFilter('size', e.target.value)}
            placeholder="Size (e.g. M, L, 32)"
            aria-label="Filter by size"
            className="input-field"
          />
          <select
            value={condition}
            onChange={(e) => updateFilter('condition', e.target.value)}
            aria-label="Filter by condition"
            className="input-field"
          >
            {CONDITIONS.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
          <div className="flex gap-2">
            <input
              type="number"
              min="0"
              value={minPrice}
              onChange={(e) => updateFilter('min_price', e.target.value)}
              placeholder="Min ETB"
              aria-label="Minimum price"
              className="input-field"
            />
            <input
              type="number"
              min="0"
              value={maxPrice}
              onChange={(e) => updateFilter('max_price', e.target.value)}
              placeholder="Max ETB"
              aria-label="Maximum price"
              className="input-field"
            />
          </div>
          <button type="button" onClick={resetFilters} className="btn-outline w-full">
            Reset Filters
          </button>
        </div>

        {/* Results */}
        {loading ? (
          <div className="mt-8 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
            {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
              <div key={n} className="h-56 animate-pulse rounded-md bg-lightgray sm:h-80 sm:rounded-lg" />
            ))}
          </div>
        ) : error ? (
          <div className="mt-10 rounded-lg border border-terracotta/40 bg-terracotta-soft p-8 text-center">
            <p className="text-sm font-medium text-navy">{error}</p>
            <button type="button" onClick={fetchProducts} className="btn-primary mt-4">
              Retry
            </button>
          </div>
        ) : products.length === 0 ? (
          <div className="mt-10 rounded-lg border border-lightgray bg-white p-12 text-center">
            <h2 className="font-display text-xl font-semibold text-navy">No matching pieces found</h2>
            <p className="mt-2 text-sm text-gray-600">
              Try clearing a filter or searching for another item.
            </p>
            <button type="button" onClick={resetFilters} className="btn-accent mt-5">
              Clear All Filters
            </button>
          </div>
        ) : (
          <div className="mt-8 grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4 lg:gap-6">
            {products.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </div>
    </>
  );
}
