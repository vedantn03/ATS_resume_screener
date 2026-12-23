import { Inbox, SearchX, AlertTriangle, UserX, FileQuestion } from 'lucide-react';

const ICONS = {
  inbox: Inbox,
  search: SearchX,
  error: AlertTriangle,
  candidate: UserX,
  route: FileQuestion
};

export default function EmptyState({ icon = 'inbox', title, description, actions }) {
  const Icon = ICONS[icon] || Inbox;
  return (
    <div className="state-block">
      <div className="state-icon">
        <Icon size={22} />
      </div>
      <h3>{title}</h3>
      {description && <p>{description}</p>}
      {Array.isArray(actions) && actions.length > 0 && (
        <div className="state-actions">
          {actions.map((action, index) => (
            <button key={index} type="button" className={`btn btn-${action.variant || 'secondary'}`} onClick={action.onClick}>
              {action.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
