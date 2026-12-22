import { Link } from 'react-router-dom';
import { formatETB } from '../utils/format';

export default function ProductCard({ product }) {
  const imageUrl = product.primary_image?.image_url;
  const isAvailable = product.availability_status === 'available' && product.stock_quantity > 0;
  const metaText = [
    product.brand || null,
    product.size ? `Size ${product.size}` : null,
    !product.brand ? product.condition_display : null,
  ]
    .filter(Boolean)
    .join(' · ');

  return (
    <Link
      to={`/products/${product.slug}`}
      className="group flex flex-col overflow-hidden rounded-md border border-lightgray bg-white transition hover:border-navy sm:rounded-lg"
    >
      <div className="relative aspect-square w-full overflow-hidden bg-cream sm:aspect-[4/5]">
        {imageUrl ? (
          <img
            src={imageUrl}
            alt={product.primary_image?.alt_text || product.name}
            loading="lazy"
            className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
          />
        ) : (
          <div className="flex h-full w-full flex-col items-center justify-center bg-cream p-3 text-center sm:p-6">
            <span className="font-display text-sm font-semibold text-navy sm:text-lg">
              {product.category?.name}
            </span>
            {(product.size || product.brand) && (
              <span className="mt-1 text-[10px] uppercase tracking-wider text-terracotta sm:text-xs">
                {product.size ? `Size ${product.size}` : product.brand}
              </span>
            )}
          </div>
        )}

        <span
          className={`absolute left-2 top-2 rounded px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide sm:left-3 sm:top-3 sm:px-2.5 sm:py-1 sm:text-[11px] ${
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

      <div className="flex flex-1 flex-col justify-between p-2.5 sm:p-4">
        <div>
          <p className="truncate text-[10px] font-medium uppercase tracking-wider text-terracotta sm:text-xs">
            {product.category?.name}
          </p>
          <h3 className="mt-0.5 font-sans text-xs font-semibold leading-snug text-navy line-clamp-2 group-hover:text-terracotta sm:mt-1 sm:text-sm">
            {product.name}
          </h3>
        </div>

        <div className="mt-2 flex flex-col gap-0.5 border-t border-lightgray pt-2 text-[11px] text-gray-600 sm:mt-3 sm:flex-row sm:items-center sm:justify-between sm:gap-2 sm:pt-3 sm:text-xs">
          <span className="truncate">{metaText}</span>
          <span className="whitespace-nowrap text-xs font-bold text-navy sm:text-sm">
            {formatETB(product.price)}
          </span>
        </div>
      </div>
    </Link>
  );
}
