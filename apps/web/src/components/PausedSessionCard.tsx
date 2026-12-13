import { ReactNode, RefObject, useId } from 'react';

export interface PausedSessionCardProps {
  contextTitle: string;
  progressText: string;
  statusText?: string;
  extraMeta?: ReactNode;
  resumeLabel?: string;
  discardLabel: string;
  discardAriaLabel?: string;
  busy?: boolean;
  headingRef?: RefObject<HTMLHeadingElement | null>;
  onResume: () => void;
  onRequestDiscard: () => void;
}

export function PausedSessionCard({
  contextTitle,
  progressText,
  statusText,
  extraMeta,
  resumeLabel = 'Reanudar',
  discardLabel,
  discardAriaLabel,
  busy = false,
  headingRef,
  onResume,
  onRequestDiscard,
}: PausedSessionCardProps) {
  const headingId = useId();

  return (
    <section
      className="card detail-grid focus-paused"
      aria-labelledby={headingId}
    >
      <div className="detail-topbar">
        <div>
          <h3 id={headingId} ref={headingRef} tabIndex={-1}>
            Sesión en pausa
          </h3>
          <p className="small muted">{contextTitle}</p>
        </div>
        <div className="badge-row">
          {extraMeta}
          <span className="state-badge pending">En pausa</span>
        </div>
      </div>

      <p className="tabular-num">
        <strong>{progressText}</strong>
      </p>

      {statusText && <p className="small muted">{statusText}</p>}

      <div className="block-actions">
        <button
          type="button"
          className="btn primary"
          disabled={busy}
          onClick={onResume}
        >
          {resumeLabel}
        </button>
        <button
          type="button"
          className="btn"
          aria-label={discardAriaLabel}
          disabled={busy}
          onClick={onRequestDiscard}
        >
          {discardLabel}
        </button>
      </div>
    </section>
  );
}
