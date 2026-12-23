export default function StatCard({ icon: Icon, iconTone = 'accent', label, value, hint }) {
  return (
    <div className="card stat-card">
      {Icon && (
        <div className={`stat-icon ${iconTone}`}>
          <Icon size={19} />
        </div>
      )}
      <div>
        <div className="stat-label">{label}</div>
        <div className="stat-value">{value}</div>
        {hint && <div className="stat-hint">{hint}</div>}
      </div>
    </div>
  );
}
