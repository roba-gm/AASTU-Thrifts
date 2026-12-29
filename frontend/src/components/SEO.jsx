import { useEffect } from 'react';

const SITE_URL = (
  import.meta.env.VITE_SITE_URL || 'https://aastu-thrifts-web-g848.onrender.com'
).replace(/\/+$/, '');

function setMetaTag(attrName, attrValue, content) {
  if (!content) return;
  let el = document.head.querySelector(`meta[${attrName}="${attrValue}"]`);
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attrName, attrValue);
    document.head.appendChild(el);
  }
  el.setAttribute('content', content);
}

export default function SEO({
  title,
  description,
  canonicalPath = '/',
  ogType = 'website',
  ogImage = `${SITE_URL}/logo.png`,
  structuredData = null,
}) {
  useEffect(() => {
    const fullTitle = title
      ? `${title} | AASTU Thrifts`
      : 'AASTU Thrifts | More Style, Less Spending.';
    const desc =
      description ||
      'Curated vintage and thrift clothing for students at Addis Ababa Science and Technology University (AASTU). Free delivery in AASTU campus.';
    const canonicalUrl = `${SITE_URL}${canonicalPath}`;

    document.title = fullTitle;
    setMetaTag('name', 'description', desc);
    setMetaTag('property', 'og:title', fullTitle);
    setMetaTag('property', 'og:description', desc);
    setMetaTag('property', 'og:type', ogType);
    setMetaTag('property', 'og:url', canonicalUrl);
    setMetaTag('property', 'og:site_name', 'AASTU Thrifts');
    setMetaTag('property', 'og:image', ogImage);
    setMetaTag('property', 'og:image:alt', 'AASTU Thrifts Logo');
    setMetaTag('name', 'twitter:card', 'summary_large_image');
    setMetaTag('name', 'twitter:title', fullTitle);
    setMetaTag('name', 'twitter:description', desc);
    setMetaTag('name', 'twitter:image', ogImage);
    setMetaTag('name', 'twitter:image:alt', 'AASTU Thrifts Logo');

    let link = document.head.querySelector('link[rel="canonical"]');
    if (!link) {
      link = document.createElement('link');
      link.setAttribute('rel', 'canonical');
      document.head.appendChild(link);
    }
    link.setAttribute('href', canonicalUrl);

    const existingJsonLd = document.getElementById('aastu-jsonld');
    if (existingJsonLd) existingJsonLd.remove();

    if (structuredData) {
      const script = document.createElement('script');
      script.id = 'aastu-jsonld';
      script.type = 'application/ld+json';
      script.textContent = JSON.stringify(structuredData);
      document.head.appendChild(script);
    }
  }, [title, description, canonicalPath, ogType, ogImage, structuredData]);

  return null;
}
