export default function ProductCard({ p }) {
  const img = p.image || (Array.isArray(p.images) ? p.images[0] : null)
  return (
    <div className="pcard">
      {img ? <img src={img} alt="" loading="lazy" /> : <div className="pcard-noimg">no image</div>}
      <div className="pcard-body">
        <div className="pcard-title" title={p.title}>{p.title}</div>
        <div className="pcard-meta">
          {p.price != null && <span className="pcard-price">{p.currency || ''} {p.price}</span>}
          {p.rating != null && <span className="pcard-rating">★ {p.rating}</span>}
        </div>
        {p.reviews_count != null && <div className="pcard-reviews">{p.reviews_count} reviews</div>}
      </div>
    </div>
  )
}
