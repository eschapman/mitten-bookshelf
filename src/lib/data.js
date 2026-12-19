import stores from '../data/stores.json';
import regions from '../data/regions.json';

export const slugify = (s) =>
  s.toLowerCase().replace(/&/g, 'and').replace(/['’.]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export const allStores = stores.map((s) => ({
  ...s,
  citySlug: slugify(s.city),
  url: `/${s.region}/${slugify(s.city)}/${s.slug}/`,
}));

export const allRegions = regions.map((r) => {
  const rs = allStores.filter((s) => s.region === r.slug);
  const cities = [...new Set(rs.map((s) => s.city))].sort().map((name) => ({
    name,
    slug: slugify(name),
    url: `/${r.slug}/${slugify(name)}/`,
    count: rs.filter((s) => s.city === name).length,
  }));
  return { ...r, url: `/${r.slug}/`, stores: rs, cities };
});

export const regionBySlug = (slug) => allRegions.find((r) => r.slug === slug);

export const typeLabel = { new: 'New books', used: 'Used books', both: 'New & used' };

export const mapPoints = (list) =>
  list.map((s) => ({ name: s.name, city: s.city, lat: s.lat, lng: s.lng, url: s.url, type: s.kind === 'comics' ? 'comics' : s.type }));
