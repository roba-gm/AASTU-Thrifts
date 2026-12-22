export default function BrandLogo({ className = '' }) {
  return (
    <div className={`inline-flex items-center gap-2.5 ${className}`}>
      <img
        src="/logo.png"
        alt="AASTU Thrifts logo"
        className="h-9 w-9 shrink-0 object-contain"
      />
      <div className="leading-none">
        <span className="font-display block text-lg font-bold tracking-tight text-navy">
          AASTU THRIFTS
        </span>
        <span className="block text-[10px] font-medium uppercase tracking-widest text-terracotta">
          More Style, Less Spending.
        </span>
      </div>
    </div>
  );
}
