import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { CATEGORY_IMAGES, imageFallback } from '../data/categories';

/** Editorial category card: photograph first, label beneath. No candy tiles. */
export default function CategoryCard({ category }) {
  return (
    <Link
      to={`/events?category=${encodeURIComponent(category.name)}`}
      className="group block overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-card transition duration-300 hover:-translate-y-0.5 hover:border-ink-900/20 hover:shadow-lift"
      aria-label={`Browse ${category.name} events`}
    >
      <span className="block aspect-[16/9] overflow-hidden">
        <img
          src={CATEGORY_IMAGES[category.name]}
          alt=""
          loading="lazy"
          onError={(e) => {
            e.currentTarget.src = imageFallback(category.name);
          }}
          className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.04]"
        />
      </span>
      <span className="flex items-start justify-between gap-3 p-4">
        <span className="min-w-0">
          <span className="block text-base font-extrabold text-ink-900">{category.name}</span>
          <span className="mt-0.5 block text-[13px] leading-snug text-ink-500">{category.tagline}</span>
        </span>
        <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-ink-400 transition group-hover:translate-x-0.5 group-hover:text-brand-600" aria-hidden />
      </span>
    </Link>
  );
}
