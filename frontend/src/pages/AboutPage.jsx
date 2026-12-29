import { Link } from 'react-router-dom';
import { Phone } from 'lucide-react';
import SEO from '../components/SEO';

export default function AboutPage() {
  return (
    <>
      <SEO
        title="About AASTU Thrifts"
        description="Learn how AASTU Thrifts brings curated vintage fashion and free campus delivery to Addis Ababa Science and Technology University."
        canonicalPath="/about"
      />
      <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 lg:px-8">
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta">Our Story</p>
        <h1 className="font-display mt-2 text-4xl font-bold text-navy">
          More Style, Less Spending.
        </h1>
        <p className="mt-6 text-base leading-relaxed text-charcoal/85">
          AASTU Thrifts is a campus-based vintage and thrift clothing store built for students at
          Addis Ababa Science and Technology University (AASTU). We source quality outerwear,
          denim, knitwear, and everyday staples—inspecting every garment for fabric durability,
          cleanliness, and accurate measurements.
        </p>

        <div className="mt-10 grid gap-6 sm:grid-cols-3">
          <div className="rounded-lg border border-lightgray bg-cream p-6">
            <h2 className="font-display text-lg font-bold text-navy">1. Reserve Online</h2>
            <p className="mt-2 text-sm text-charcoal/80">
              Add your favorite one-of-a-kind vintage piece to your bag and place an order to hold
              it immediately.
            </p>
          </div>
          <div className="rounded-lg border border-lightgray bg-cream p-6">
            <h2 className="font-display text-lg font-bold text-navy">2. Pay & Upload Proof</h2>
            <p className="mt-2 text-sm text-charcoal/80">
              Transfer the exact product subtotal via Telebirr or Bank Transfer and upload your
              payment screenshot.
            </p>
          </div>
          <div className="rounded-lg border border-lightgray bg-cream p-6">
            <h2 className="font-display text-lg font-bold text-navy">3. Free Campus Delivery</h2>
            <p className="mt-2 text-sm text-charcoal/80">
              Once verified, choose free delivery anywhere in AASTU campus or quick pickup at Main
              Gate or Student Lounge.
            </p>
          </div>
        </div>

        <div className="mt-10 flex flex-wrap items-center gap-4">
          <Link to="/shop" className="btn-accent">
            Browse Available Pieces
          </Link>
          <a href="tel:+25966710493" className="btn-outline inline-flex items-center gap-2">
            <Phone className="h-4 w-4 text-terracotta" />
            <span>Call +25966710493</span>
          </a>
        </div>
      </div>
    </>
  );
}
