import { Icon } from "./ui/Icons";

export default function HealthAlertPanel({ health, compact = false, onClose }) {
  if (!health || health.level === "ok") {
    return (
      <div className={`health-alert-panel ok ${compact ? "compact" : ""}`}>
        <div className="health-alert-head">
          <Icon name="check" size={18} />
          <div>
            <strong>System Healthy</strong>
            <p>All metrics within normal limits — no warnings.</p>
          </div>
          {onClose && (
            <button type="button" className="health-alert-close" onClick={onClose} aria-label="Close">✕</button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className={`health-alert-panel ${health.level} ${compact ? "compact" : ""}`}>
      <div className="health-alert-head">
        <Icon name="alert" size={20} />
        <div>
          <strong>{health.label} — {health.issues.length} issue{health.issues.length > 1 ? "s" : ""} found</strong>
          <p>{health.summary}</p>
        </div>
        {onClose && (
          <button type="button" className="health-alert-close" onClick={onClose} aria-label="Close">✕</button>
        )}
      </div>
      <ul className="health-issue-list">
        {health.issues.map((issue, i) => (
          <li key={i} className={`health-issue ${issue.severity}`}>
            <div className="health-issue-top">
              <span className={`issue-badge ${issue.severity}`}>{issue.severity === "critical" ? "Critical" : "Warning"}</span>
              <strong>{issue.message}</strong>
            </div>
            <p className="issue-detail">{issue.detail}</p>
            {issue.fix && <p className="issue-fix"><Icon name="check" size={12} /> {issue.fix}</p>}
          </li>
        ))}
      </ul>
    </div>
  );
}
