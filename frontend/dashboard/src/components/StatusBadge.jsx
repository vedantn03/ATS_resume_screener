const LABELS = {
  new: 'New',
  shortlisted: 'Shortlisted',
  rejected: 'Rejected',
  review: 'Needs review'
};

export default function StatusBadge({ status }) {
  const key = LABELS[status] ? status : 'new';
  return <span className={`status-badge status-${key}`}>{LABELS[key]}</span>;
}
