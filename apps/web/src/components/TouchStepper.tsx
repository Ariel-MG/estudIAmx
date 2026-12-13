import { useId } from 'react';

interface TouchStepperProps {
  label: string;
  value: number;
  min: number;
  max: number;
  displayValue?: string;
  decrementLabel: string;
  incrementLabel: string;
  onDecrement: () => void;
  onIncrement: () => void;
  note?: string;
}

/** Control táctil (−/+ ≥44 px) para ajustar bloques semanales sin campos numéricos pequeños. */
export function TouchStepper({
  label,
  value,
  min,
  max,
  displayValue,
  decrementLabel,
  incrementLabel,
  onDecrement,
  onIncrement,
  note,
}: TouchStepperProps) {
  const labelId = useId();
  const noteId = useId();

  return (
    <div className="stepper-field">
      <span id={labelId} className="stepper-label">
        {label}
      </span>
      <div
        className="stepper-control"
        role="group"
        aria-labelledby={labelId}
        aria-describedby={note ? noteId : undefined}
      >
        <button
          type="button"
          className="btn stepper-btn"
          aria-label={decrementLabel}
          disabled={value <= min}
          onClick={onDecrement}
        >
          <span aria-hidden="true">−</span>
        </button>
        <span className="stepper-value tabular-num">{displayValue ?? String(value)}</span>
        <button
          type="button"
          className="btn stepper-btn"
          aria-label={incrementLabel}
          disabled={value >= max}
          onClick={onIncrement}
        >
          <span aria-hidden="true">+</span>
        </button>
      </div>
      {note && (
        <span id={noteId} className="caption">
          {note}
        </span>
      )}
    </div>
  );
}
