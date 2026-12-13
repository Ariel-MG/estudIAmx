import { RefObject, useEffect, useId, useRef } from 'react';

export interface FocusConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  warning?: string;
  confirmLabel: string;
  cancelLabel: string;
  confirmVariant?: 'primary' | 'secondary' | 'warning';
  pending?: boolean;
  returnFocusRef?: RefObject<HTMLElement | null>;
  onConfirm: () => void;
  onCancel: () => void;
}

interface FocusConfirmDialogInnerProps extends Omit<FocusConfirmDialogProps, 'open'> {}

function FocusConfirmDialogInner({
  title,
  description,
  warning,
  confirmLabel,
  cancelLabel,
  confirmVariant = 'primary',
  pending = false,
  returnFocusRef,
  onConfirm,
  onCancel,
}: FocusConfirmDialogInnerProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const cancelRef = useRef<HTMLButtonElement | null>(null);
  const titleId = useId();
  const descId = useId();
  const warningId = useId();

  useEffect(() => {
    const el = dialogRef.current;
    if (!el) return;

    const previousFocus =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const supportsModal = typeof el.showModal === 'function';

    if (supportsModal) {
      if (!el.open) el.showModal();
    } else {
      el.setAttribute('open', '');
    }

    cancelRef.current?.focus();

    return () => {
      if (supportsModal) {
        if (el.open) el.close();
      } else {
        el.removeAttribute('open');
      }

      if (
        !supportsModal ||
        !document.activeElement ||
        document.activeElement === document.body ||
        el.contains(document.activeElement)
      ) {
        if (previousFocus && previousFocus !== document.body && previousFocus.isConnected) {
          previousFocus.focus();
        } else if (returnFocusRef?.current?.isConnected) {
          returnFocusRef.current.focus();
        }
      }
    };
  }, [returnFocusRef]);

  const confirmClass =
    confirmVariant === 'primary'
      ? 'btn primary'
      : confirmVariant === 'warning'
        ? 'btn review'
        : 'btn';

  return (
    <dialog
      ref={dialogRef}
      className="focus-guard"
      aria-labelledby={titleId}
      aria-describedby={warning ? `${descId} ${warningId}` : descId}
      onCancel={(event) => {
        event.preventDefault();
        if (!pending) {
          onCancel();
        }
      }}
    >
      <h2 id={titleId} className="focus-guard__title">
        {title}
      </h2>
      <p id={descId} className="focus-guard__desc">
        {description}
      </p>
      {warning && (
        <p id={warningId} className="notice-box focus-guard__warning">
          {warning}
        </p>
      )}
      <div className="focus-guard__actions">
        <button
          ref={cancelRef}
          type="button"
          className="btn"
          disabled={pending}
          onClick={onCancel}
        >
          {cancelLabel}
        </button>
        <button
          type="button"
          className={confirmClass}
          disabled={pending}
          onClick={onConfirm}
        >
          {confirmLabel}
        </button>
      </div>
    </dialog>
  );
}

export function FocusConfirmDialog({ open, ...props }: FocusConfirmDialogProps) {
  if (!open) return null;
  return <FocusConfirmDialogInner {...props} />;
}
