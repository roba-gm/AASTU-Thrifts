import { Link } from 'react-router-dom';

export default function Footer() {
  return (
    <footer className="mt-20 border-t border-lightgray bg-navy text-offwhite">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <h2 className="font-display text-2xl font-bold tracking-tight text-offwhite">
              AASTU THRIFTS
            </h2>
            <p className="mt-1 text-sm font-medium text-terracotta">More Style, Less Spending.</p>
            <p className="mt-4 max-w-md text-sm leading-relaxed text-lightgray">
              Curated vintage and thrift clothing for students at Addis Ababa Science and Technology
              University (AASTU), Ethiopia. Handpicked one-of-a-kind pieces with free delivery in
              AASTU campus.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-terracotta">
              Explore
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm text-lightgray">
              <li>
                <Link to="/shop" className="transition hover:text-white">
                  Shop All Pieces
                </Link>
              </li>
              <li>
                <Link to="/about" className="transition hover:text-white">
                  Our Story
                </Link>
              </li>
              <li>
                <Link to="/account" className="transition hover:text-white">
                  Track Orders
                </Link>
              </li>
              <li>
                <Link to="/cart" className="transition hover:text-white">
                  Shopping Bag
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-terracotta">
              Campus Policies
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm text-lightgray">
              <li>Free delivery in AASTU campus</li>
              <li>Campus pickup at AASTU Main Gate or Student Lounge</li>
              <li>Manual payment via Telebirr or Bank Transfer</li>
              <li>Unique pieces sold on a first-confirmed basis</li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-4 border-t border-navy-light pt-6 text-xs text-lightgray sm:flex-row sm:items-center">
          <p>AASTU Thrifts — Addis Ababa Science and Technology University</p>
          <p>More Style, Less Spending.</p>
        </div>
      </div>
    </footer>
  );
}
