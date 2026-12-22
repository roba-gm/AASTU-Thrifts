import { Link } from 'react-router-dom';
import SEO from '../components/SEO';

export default function NotFoundPage() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-20 text-center">
      <SEO title="Page Not Found" />
      <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">404</p>
      <h1 className="font-display mt-2 text-3xl font-bold text-navy">Page Not Found</h1>
      <p className="mt-3 text-sm text-gray-600">
        The page you are looking for does not exist or has moved.
      </p>
      <Link to="/shop" className="btn-primary mt-6">
        Return to Shop
      </Link>
    </div>
  );
}
