import { Link } from 'react-router-dom';
import { ArrowUp, ArrowDown, Eye, ThumbsUp, Ban, Scale } from 'lucide-react';
import ScorePill from './ScoreIndicator';
import StatusBadge from './StatusBadge';

// Provenance chip: the backend marks matcher outputs with is_mock. The
// dashboard surfaces that flag truthfully instead of hiding it.
function ResultSourceChip({ isMock }) {
  return isMock ? (
    <span className="chip warning" title="The backend's current matcher labelled these results as mock.">mock matcher</span>
  ) : (
    <span className="chip success" title="Results produced by the real matching pipeline.">real matcher</span>
  );
}

const SORTABLE_COLUMNS = [
  { key: 'overall_score', label: 'Overall' },
  { key: 'scores.skill', label: 'Skill' },
  { key: 'scores.semantic', label: 'Semantic' },
  { key: 'scores.experience', label: 'Exp.' },
  { key: 'scores.education', label: 'Edu.' }
];

function resolve(row, path) {
  return path.split('.').reduce((acc, part) => (acc ? acc[part] : undefined), row);
}

// Leaderboard table. Scores are displayed exactly as supplied (N/A when null).
// Sorting with nulls keeps unavailable values last in descending direction.
export default function CandidateTable({ rows, sortKey, sortDir, onSort, selectedIds, onToggleCompare, onStatus }) {
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Rank</th>
            <th>Candidate</th>
            <th className="sortable" onClick={() => onSort('overall_score')}>
              Overall {sortKey === 'overall_score' && <span className="sort-indicator">{sortDir === 'desc' ? <ArrowUp size={10} /> : <ArrowDown size={10} />}</span>}
            </th>
            {SORTABLE_COLUMNS.slice(1).map((column) => (
              <th key={column.key} className="sortable" onClick={() => onSort(column.key)}>
                {column.label} {sortKey === column.key && <span className="sort-indicator">{sortDir === 'desc' ? <ArrowUp size={10} /> : <ArrowDown size={10} />}</span>}
              </th>
            ))}
            <th>Status</th>
            <th>Source</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const isSelected = selectedIds.includes(row.candidate_id);
            return (
              <tr key={row.candidate_id} className={isSelected ? 'row-selected' : undefined}>
                <td className={`rank-cell${row.rank <= 3 ? ' rank-top' : ''}`}>{row.rank ? `#${row.rank}` : '—'}</td>
                <td className="candidate-cell">
                  <strong>{row.name}</strong>
                  <span>{row.email}</span>
                </td>
                <td><ScorePill value={row.overall_score} /></td>
                <td><ScorePill value={resolve(row, 'scores.skill')} /></td>
                <td><ScorePill value={resolve(row, 'scores.semantic')} /></td>
                <td><ScorePill value={resolve(row, 'scores.experience')} /></td>
                <td><ScorePill value={resolve(row, 'scores.education')} /></td>
                <td><StatusBadge status={row.status} /></td>
                <td><ResultSourceChip isMock={row.is_mock} /></td>
                <td>
                  <div className="row-actions">
                    <Link className="btn btn-secondary btn-sm" to={`/candidate/${row.job_id}/${row.candidate_id}`} title="View candidate details">
                      <Eye size={13} /> View
                    </Link>
                    <button
                      type="button"
                      className="btn btn-success btn-sm"
                      onClick={() => onStatus(row.job_id, row.candidate_id, 'shortlisted')}
                      disabled={row.status === 'shortlisted'}
                      title="Shortlist candidate"
                    >
                      <ThumbsUp size={13} /> Shortlist
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost-danger btn-sm"
                      onClick={() => onStatus(row.job_id, row.candidate_id, 'rejected')}
                      disabled={row.status === 'rejected'}
                      title="Reject candidate"
                    >
                      <Ban size={13} /> Reject
                    </button>
                    <button
                      type="button"
                      className={`btn btn-sm ${isSelected ? 'btn-primary' : 'btn-secondary'}`}
                      onClick={() => onToggleCompare(row.candidate_id)}
                      title="Select for comparison"
                    >
                      <Scale size={13} /> {isSelected ? 'Selected' : 'Compare'}
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
