import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { Menu, Phone, Search, ShoppingBag, User, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import BrandLogo from './BrandLogo';

export default function Navbar() {
  const { isAuthenticated, user } = useAuth();
  const { cart } = useCart();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const navigate = useNavigate();

  const handleSearch = (e) => {
    e.preventDefault();
    const q = searchTerm.trim();
    navigate(q ? `/shop?search=${encodeURIComponent(q)}` : '/shop');
    setMobileOpen(false);
  };

  const navLinkClass = ({ isActive }) =>
    `text-sm font-medium transition ${
      isActive ? 'text-terracotta' : 'text-navy hover:text-terracotta'
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-lightgray bg-offwhite/95 backdrop-blur">
      {/* Mandatory Top Announcement Bar on every page */}
      <div className="bg-navy px-4 py-2 text-center text-xs font-medium tracking-wide text-offwhite sm:text-sm">
        <span>Free delivery in AASTU campus</span>
        <span className="mx-2 text-lightgray/50">|</span>
        <a
          href="tel:+25966710493"
          className="inline-flex items-center gap-1 underline decoration-terracotta underline-offset-2 transition hover:text-terracotta"
        >
          <Phone className="h-3.5 w-3.5" />
          <span>Call +25966710493</span>
        </a>
      </div>

      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
        <Link to="/" aria-label="AASTU Thrifts Home">
          <BrandLogo />
        </Link>

        <nav className="hidden items-center gap-7 md:flex" aria-label="Main Navigation">
          <NavLink to="/" end className={navLinkClass}>
            Home
          </NavLink>
          <NavLink to="/shop" className={navLinkClass}>
            Shop
          </NavLink>
          <Link to="/#categories" className="text-sm font-medium text-navy transition hover:text-terracotta">
            Categories
          </Link>
          <NavLink to="/about" className={navLinkClass}>
            About
          </NavLink>
        </nav>

        <div className="flex items-center gap-3">
          <form onSubmit={handleSearch} className="hidden items-center sm:flex">
            <div className="relative">
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search vintage pieces..."
                aria-label="Search products"
                className="w-44 rounded-md border border-lightgray bg-white py-1.5 pl-3 pr-8 text-sm text-charcoal focus:border-navy focus:outline-none lg:w-56"
              />
              <button
                type="submit"
                aria-label="Submit search"
                className="absolute right-2 top-1/2 -translate-y-1/2 text-navy hover:text-terracotta"
              >
                <Search className="h-4 w-4" />
              </button>
            </div>
          </form>

          <Link
            to="/cart"
            aria-label="Shopping Cart"
            className="relative inline-flex items-center rounded-md p-2 text-navy transition hover:bg-cream"
          >
            <ShoppingBag className="h-5 w-5" />
            {cart.item_count > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-terracotta px-1 text-[10px] font-semibold text-white">
                {cart.item_count}
              </span>
            )}
          </Link>

          <Link
            to={isAuthenticated ? '/account' : '/login'}
            aria-label={isAuthenticated ? 'Account' : 'Login'}
            className="inline-flex items-center gap-1.5 rounded-md border border-lightgray bg-white px-3 py-1.5 text-sm font-medium text-navy transition hover:border-navy"
          >
            <User className="h-4 w-4" />
            <span className="hidden sm:inline">
              {isAuthenticated ? user?.full_name?.split(' ')[0] || 'Account' : 'Sign In'}
            </span>
          </Link>

          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="inline-flex items-center rounded-md p-2 text-navy md:hidden"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-lightgray bg-offwhite px-4 py-4 md:hidden">
          <form onSubmit={handleSearch} className="mb-4 flex gap-2">
            <input
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search vintage pieces..."
              className="input-field"
            />
            <button type="submit" className="btn-primary px-4">
              Search
            </button>
          </form>
          <div className="flex flex-col gap-3">
            <Link to="/" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-navy">
              Home
            </Link>
            <Link to="/shop" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-navy">
              Shop All
            </Link>
            <Link to="/about" onClick={() => setMobileOpen(false)} className="text-sm font-medium text-navy">
              About
            </Link>
            <Link
              to={isAuthenticated ? '/account' : '/login'}
              onClick={() => setMobileOpen(false)}
              className="text-sm font-medium text-navy"
            >
              {isAuthenticated ? 'My Account & Orders' : 'Sign In / Register'}
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
